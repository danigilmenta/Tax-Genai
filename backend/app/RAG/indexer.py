import os
import logging
from langchain_text_splitters import RecursiveCharacterTextSplitter
from app.utils.llm import get_embeddings
from langchain_community.vectorstores import Chroma
from langchain_community.retrievers import BM25Retriever
from langchain_core.documents import Document
from app.config import settings

logger = logging.getLogger(__name__)

# Global variables to cache vectorstore and BM25 retriever
_vectorstore = None
_bm25_retriever = None
_all_documents = []

def get_data_filepath():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_dir, "data", "tax_laws.txt")

def initialize_rag():
    global _vectorstore, _bm25_retriever, _all_documents
    
    persist_dir = settings.CHROMA_PERSIST_DIRECTORY
    data_file = get_data_filepath()
    
    # Check if OpenAI Key is configured
    if not settings.OPENAI_API_KEY:
        logger.warning("OPENAI_API_KEY is not configured. RAG initialization will be limited.")
        return
        
    embeddings = get_embeddings()
    
    # Load and chunk documents
    if os.path.exists(data_file):
        try:
            with open(data_file, "r", encoding="utf-8") as f:
                content = f.read()
                
            # Split by section markers or use RecursiveCharacterTextSplitter
            splitter = RecursiveCharacterTextSplitter(
                chunk_size=800,
                chunk_overlap=100,
                separators=["\n\n", "\n", " ", ""]
            )
            chunks = splitter.split_text(content)
            _all_documents = [
                Document(page_content=chunk, metadata={"source": "tax_laws.txt", "chunk_index": i})
                for i, chunk in enumerate(chunks)
            ]
            logger.info(f"Loaded {len(_all_documents)} chunks from {data_file}")
        except Exception as e:
            logger.error(f"Error reading tax_laws.txt: {e}")
            _all_documents = []
    else:
        logger.error(f"Seed file not found at {data_file}")
        _all_documents = []

    # Initialize Chroma Vector Store
    try:
        # If directory doesn't exist, Chroma will create it
        _vectorstore = Chroma(
            persist_directory=persist_dir,
            embedding_function=embeddings,
            collection_name="indian_tax_laws"
        )
        
        # Check if the vector store already has documents
        # Chroma doesn't have a direct len(), but we can get all keys
        existing_docs = _vectorstore.get()
        if not existing_docs or not existing_docs.get("ids"):
            if _all_documents:
                logger.info("Chroma index is empty. Ingesting tax seed documents...")
                _vectorstore.add_documents(_all_documents)
                # Persist is automatic in newer chroma versions, but calling if available
                if hasattr(_vectorstore, "persist"):
                    _vectorstore.persist()
                logger.info("Chroma index populated successfully.")
        else:
            logger.info(f"Chroma index loaded from {persist_dir} with {len(existing_docs.get('ids', []))} documents.")
            # If we don't have local documents populated in memory, load them from vector store
            if not _all_documents and existing_docs.get("documents"):
                _all_documents = [
                    Document(page_content=doc, metadata=meta)
                    for doc, meta in zip(existing_docs["documents"], existing_docs["metadatas"])
                ]
    except Exception as e:
        logger.error(f"Failed to initialize ChromaDB: {e}")
        # Fallback to in-memory Chroma if persistent fails
        try:
            _vectorstore = Chroma.from_documents(
                documents=_all_documents,
                embedding=embeddings,
                collection_name="indian_tax_laws_temp"
            )
            logger.info("Initialized temporary in-memory Chroma database.")
        except Exception as ex:
            logger.critical(f"Failed to create even temporary Chroma: {ex}")

    # Initialize BM25 Retriever for keyword matching
    if _all_documents:
        try:
            _bm25_retriever = BM25Retriever.from_documents(_all_documents)
            _bm25_retriever.k = 3
            logger.info("BM25 Keyword Retriever initialized.")
        except Exception as e:
            logger.error(f"Failed to initialize BM25: {e}")

def hybrid_search(query: str, k: int = 3) -> str:
    """
    Performs hybrid search by querying the dense vector store (Chroma)
    and the sparse keyword retriever (BM25), then merging and ranking
    the results using Reciprocal Rank Fusion (RRF).
    """
    global _vectorstore, _bm25_retriever
    
    # Lazy load if not initialized
    if _vectorstore is None:
        initialize_rag()
        
    rrf_scores = {}
    doc_map = {}  # Map content hash/string to document objects
    
    # 1. Dense Semantic Vector Search
    if _vectorstore is not None:
        try:
            vector_docs = _vectorstore.similarity_search(query, k=k)
            for rank, doc in enumerate(vector_docs):
                content = doc.page_content
                doc_map[content] = doc
                # RRF formula: score = sum( 1 / (60 + rank) )
                rrf_scores[content] = rrf_scores.get(content, 0.0) + 1.0 / (60.0 + rank + 1)
        except Exception as e:
            logger.error(f"Vector search failed: {e}")
            
    # 2. Sparse Lexical BM25 Search
    if _bm25_retriever is not None:
        try:
            # BM25 retrieve top results
            keyword_docs = _bm25_retriever.invoke(query)
            for rank, doc in enumerate(keyword_docs):
                content = doc.page_content
                doc_map[content] = doc
                # Accumulate RRF score for sparse hit
                rrf_scores[content] = rrf_scores.get(content, 0.0) + 1.0 / (60.0 + rank + 1)
        except Exception as e:
            logger.error(f"BM25 search failed: {e}")
            
    # Sort unique contents by their accumulated RRF score descending
    sorted_contents = sorted(rrf_scores.keys(), key=lambda x: rrf_scores[x], reverse=True)
    results = [doc_map[content] for content in sorted_contents]
    
    if results:
        logger.info(f"Hybrid Search RRF complete. Merged {len(results)} docs down to top {k}.")
    
    # Format context up to top k results
    formatted_context = ""
    for i, doc in enumerate(results[:k]):
        formatted_context += f"--- Knowledge Source [{i+1}] ---\n{doc.page_content}\n\n"
        
    return formatted_context.strip()
