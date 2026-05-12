"""
Configuration Management for AI Agent System
Handles all environment variables, LLM configs, and system settings.
Compatible with pydantic v2 (Python 3.14+)
"""
import os
from pathlib import Path
from dotenv import load_dotenv
from pydantic_settings import BaseSettings
from pydantic import Field
from typing import Optional, List

# Load environment variables
load_dotenv()

class Settings(BaseSettings):
    """Central configuration for the AI Agent Platform."""

    # Project
    PROJECT_NAME: str = "Artify AI Agent Platform"
    VERSION: str = "1.0.0"
    DEBUG: bool = False

    # LLM Configuration
    LLM_PROVIDER: str = Field(default="mock")
    OLLAMA_BASE_URL: str = Field(default="http://localhost:11434")
    OLLAMA_MODEL: str = Field(default="llama3")

    # Free HuggingFace Fallback
    HUGGINGFACE_API_TOKEN: Optional[str] = Field(default=None)
    HF_MODEL: str = Field(default="microsoft/DialoGPT-medium")

    # RAG & Vector DB
    VECTOR_DB: str = Field(default="faiss")
    FAISS_INDEX_PATH: str = Field(default="./data/faiss_index")
    EMBEDDING_MODEL: str = Field(default="sentence-transformers/all-MiniLM-L6-v2")

    # APIs
    SERPAPI_KEY: Optional[str] = Field(default=None)
    NEWSAPI_KEY: Optional[str] = Field(default=None)
    OPENWEATHER_KEY: Optional[str] = Field(default=None)

    # Database
    DATABASE_URL: str = Field(default="sqlite:///data/agent_memory.db")
    REDIS_URL: Optional[str] = Field(default=None)

    # Monitoring
    ENABLE_MONITORING: bool = Field(default=True)
    LOG_LEVEL: str = Field(default="INFO")

    # Deployment
    API_HOST: str = Field(default="0.0.0.0")
    API_PORT: int = Field(default=8000)

    # Agent Configuration
    MAX_ITERATIONS: int = 15
    TEMPERATURE: float = 0.7
    MAX_TOKENS: int = 2048
    TIMEOUT_SECONDS: int = 120

    # Cost Tracking
    COST_PER_INPUT_TOKEN: float = 0.0
    COST_PER_OUTPUT_TOKEN: float = 0.0

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        env_prefix = ""

# Global settings instance
settings = Settings()

# Paths
BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = BASE_DIR / "data"
LOGS_DIR = BASE_DIR / "logs"
DOCS_DIR = BASE_DIR / "docs"

# Ensure directories exist
DATA_DIR.mkdir(exist_ok=True)
LOGS_DIR.mkdir(exist_ok=True)
