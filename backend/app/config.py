import os
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

# Load .env file if it exists
load_dotenv(override=True)

class Settings(BaseSettings):
    PORT: int = 8000
    DATABASE_URL: str = "sqlite:///./tax_advisor.db"
    JWT_SECRET: str = "super-secret-jwt-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    CHROMA_PERSIST_DIRECTORY: str = "./chroma_db"
    OPENAI_API_KEY: str = ""
    
    # LangSmith Tracing
    LANGCHAIN_TRACING_V2: str = "false"
    LANGCHAIN_ENDPOINT: str = "https://api.smith.langchain.com"
    LANGCHAIN_API_KEY: str = ""
    LANGCHAIN_PROJECT: str = "tax-planning-advisor-india"

    class Config:
        env_file = ".env"
        extra = "ignore"

settings = Settings()

# Secure fallback for default JWT_SECRET
import secrets
import logging
config_logger = logging.getLogger("app.config")

if settings.JWT_SECRET == "super-secret-jwt-key-change-in-production":
    env_jwt_secret = os.environ.get("JWT_SECRET")
    if env_jwt_secret and env_jwt_secret != "super-secret-jwt-key-change-in-production":
        settings.JWT_SECRET = env_jwt_secret
    else:
        settings.JWT_SECRET = secrets.token_hex(32)
        config_logger.warning(
            "JWT_SECRET is not configured or set to default! "
            "Generated a temporary secure random secret key. "
            "Warning: Existing user sessions will expire upon server restart."
        )

# Configure environment variables for LangChain/OpenAI manually
if settings.OPENAI_API_KEY:
    os.environ["OPENAI_API_KEY"] = settings.OPENAI_API_KEY
if settings.LANGCHAIN_TRACING_V2.lower() == "true":
    os.environ["LANGCHAIN_TRACING_V2"] = "true"
    os.environ["LANGCHAIN_ENDPOINT"] = settings.LANGCHAIN_ENDPOINT
    if settings.LANGCHAIN_API_KEY:
        os.environ["LANGCHAIN_API_KEY"] = settings.LANGCHAIN_API_KEY
    os.environ["LANGCHAIN_PROJECT"] = settings.LANGCHAIN_PROJECT
