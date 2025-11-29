from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path
import os

# Define the base directory for relative path resolution
BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent

class Settings(BaseSettings):
    """
    Application settings loaded from environment variables and .env file.
    """
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / '.env', 
        extra='ignore'
    )

    # Core Settings
    APP_NAME: str = "GroundTruth Engine"
    DEBUG: bool = True
    
    # Database Settings
    MONGO_URI: str
    MONGO_DB_NAME: str

    # LLM Settings
    OPENAI_API_KEY: str # Kept for potential fallback, though using GEMINI
    
    # Gemini LLM Settings (Primary LLM for explanation)
    GEMINI_API_KEY: str
    GEMINI_MODEL: str = "gemini-2.5-flash"
    
    # API Keys
    YOUTUBE_API_KEY: str
    
    # Reddit API Keys 
    REDDIT_CLIENT_ID: str = ""
    REDDIT_CLIENT_SECRET: str = ""
    REDDIT_USERNAME: str = ""
    REDDIT_PASSWORD: str = ""
    
    # ChromaDB
    CHROMA_PERSIST_DIR: str
    CHROMA_COLLECTION: str = "suspicious_boosters"

# Global settings instance
settings = Settings()