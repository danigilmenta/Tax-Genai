import logging
from typing import Dict, Any
from app.utils.llm import get_llm
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import AIMessage
from pydantic import BaseModel, Field
from app.agents.state import TaxAdvisorState
from app.RAG import hybrid_search
from app.utils.observability import build_trace_config

logger = logging.getLogger(__name__)

class SearchQueryExtractor(BaseModel):
    query: str = Field(description="The optimal search query to lookup tax laws and sections relevant to the user's latest questions.")

def rag_retriever_agent(state: TaxAdvisorState) -> Dict[str, Any]:
    """
    Formulates a targeted search query from the user's question,
    queries the vector/BM25 database, sets retrieved_context, and generates a response.
    """
    logger.info("Running RAG Retrieval Agent...")
    
    user_id = state.get("user_id")
    session_id = state.get("session_id", "")
    
    # 1. Extract search term using LLM
    llm = get_llm(temperature=0.0)
    structured_llm = llm.with_structured_output(SearchQueryExtractor)
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", (
            "You are a search query optimizer for an Indian Taxation knowledge base.\n"
            "Analyze the conversation and formulate a concise search term (e.g., 'Section 80D limits', 'HRA metro vs non metro', 'NPS 80CCD2 employer limit').\n"
            "Focus on the most recent questions or statements from the user."
        )),
        ("placeholder", "{messages}")
    ])
    
    chain = prompt | structured_llm
    
    # Build LangSmith trace config for query extraction
    query_trace_config = build_trace_config(
        run_name="rag_query_extraction",
        agent_name="rag_retriever",
        user_id=user_id,
        session_id=session_id,
        tags=["rag", "query-extraction"],
    )
    
    try:
        extraction = chain.invoke({"messages": state["messages"]}, config=query_trace_config)
        search_query = extraction.query
        logger.info(f"Extracted Search Query: {search_query}")
    except Exception as e:
        logger.error(f"Failed to extract search query: {e}")
        # Fallback query: extract last message content
        search_query = state["messages"][-1].content if state["messages"] else "Indian income tax laws"
        
    # 2. Run hybrid search
    context = hybrid_search(search_query, k=3)
    logger.info(f"RAG search retrieved {len(context)} characters of context.")
    
    # 3. Generate answer based on retrieved context
    llm_for_answer = get_llm(temperature=0.3)
    answer_prompt = ChatPromptTemplate.from_messages([
        ("system", (
            "You are a helpful, expert Indian Tax Planning Advisor.\n"
            "Answer the user's question clearly, concisely, and accurately using the provided Tax Law context.\n"
            "Cite relevant Income Tax sections (e.g., Section 80C, Section 80D, etc.) when appropriate.\n"
            "If the context doesn't contain enough information, use your knowledge of Indian Income Tax laws to answer, "
            "but prioritize the facts in the retrieved context.\n\n"
            "Tax Law Context:\n{context}"
        )),
        ("placeholder", "{messages}")
    ])
    
    answer_chain = answer_prompt | llm_for_answer
    
    # Build LangSmith trace config for answer generation
    answer_trace_config = build_trace_config(
        run_name="rag_answer_generation",
        agent_name="rag_retriever",
        user_id=user_id,
        session_id=session_id,
        tags=["rag", "answer-generation"],
        extra_metadata={
            "search_query": search_query,
            "context_length": len(context),
        },
    )
    
    try:
        response = answer_chain.invoke({"messages": state["messages"], "context": context}, config=answer_trace_config)
        answer_content = response.content
    except Exception as e:
        logger.error(f"Failed to generate answer from RAG context: {e}")
        answer_content = "I could not retrieve specific tax information at this time. Please check your query or try again."
        
    # 4. Return updated context and answer message
    return {
        "retrieved_context": context,
        "messages": [AIMessage(content=answer_content, name="TaxAdvisorRAG")],
        "next_agent": "supervisor"
    }
