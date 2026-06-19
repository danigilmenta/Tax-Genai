import logging
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from app.config import settings

logger = logging.getLogger(__name__)

def get_llm(temperature: float = 0.0) -> ChatOpenAI:
    """
    Returns a configured ChatOpenAI model.
    Detects if the API key belongs to OpenRouter (starts with 'sk-or-')
    and sets the base URL and model mappings accordingly.
    """
    api_key = settings.OPENAI_API_KEY
    
    if api_key and api_key.startswith("sk-or-"):
        logger.info("OpenRouter key detected. Configuring LLM with OpenRouter endpoints.")
        return ChatOpenAI(
            openai_api_base="https://openrouter.ai/api/v1",
            openai_api_key=api_key,
            model_name="openai/gpt-4o-mini",
            temperature=temperature,
            model_kwargs={
                "extra_headers": {
                    "HTTP-Referer": "http://localhost:3000",
                    "X-Title": "AI Tax Advisor"
                }
            }
        )
    else:
        logger.info("Using standard OpenAI endpoints for LLM.")
        return ChatOpenAI(
            model="gpt-4o-mini",
            temperature=temperature
        )

def get_embeddings() -> OpenAIEmbeddings:
    """
    Returns configured OpenAIEmbeddings.
    Detects if the API key belongs to OpenRouter (starts with 'sk-or-')
    and routes through OpenRouter endpoints.
    """
    api_key = settings.OPENAI_API_KEY
    
    if api_key and api_key.startswith("sk-or-"):
        logger.info("OpenRouter key detected. Configuring Embeddings with OpenRouter endpoints.")
        return OpenAIEmbeddings(
            openai_api_base="https://openrouter.ai/api/v1",
            openai_api_key=api_key,
            model="openai/text-embedding-3-small"
        )
    else:
        logger.info("Using standard OpenAI endpoints for Embeddings.")
        return OpenAIEmbeddings(
            model="text-embedding-3-small"
        )
