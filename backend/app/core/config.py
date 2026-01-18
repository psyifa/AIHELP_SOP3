"""
Application Configuration
Settings and configuration management
"""

from pydantic_settings import BaseSettings
from typing import List, Optional
import os
import json

class Settings(BaseSettings):
    # Application
    APP_NAME: str = "SIG SOP Chatbot"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    
    # API
    API_V1_PREFIX: str = "/api/v1"
    BACKEND_CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:5173"]
    
    # Groq
    GROQ_API_KEY: str
    GROQ_MODEL: str = "llama-3.3-70b-versatile"
    LLM_FALLBACK_CHAIN: str = "groq"
    
    # Supabase - API Keys
    SUPABASE_URL: str
    SUPABASE_SERVICE_ROLE_KEY: str
    SUPABASE_KEY: Optional[str] = None  # Will use SERVICE_ROLE_KEY if not provided
    
    # Supabase - Database Direct Connection (optional, for advanced usage)
    SUPABASE_DB_HOST: Optional[str] = None
    SUPABASE_DB_PORT: Optional[int] = None
    SUPABASE_DB_NAME: Optional[str] = None
    SUPABASE_DB_USER: Optional[str] = None
    SUPABASE_DB_PASSWORD: Optional[str] = None
    
    # Embeddings
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    EMBEDDING_DIMENSION: int = 384
    CHUNK_SIZE: int = 500
    CHUNK_OVERLAP: int = 50
    
    # Vector Store
    VECTOR_STORE_COLLECTION: str = "sop_documents"
    SIMILARITY_TOP_K: int = 5
    SIMILARITY_THRESHOLD: float = 0.7
    
    # LLM
    LLM_TEMPERATURE: float = 0.1
    LLM_MAX_TOKENS: int = 1024
    
    @property
    def supabase_key(self) -> str:
        """Get Supabase key - prioritize SERVICE_ROLE_KEY for full access"""
        return self.SUPABASE_KEY or self.SUPABASE_SERVICE_ROLE_KEY
    
    def parse_cors_origins(self) -> List[str]:
        """Parse CORS origins if provided as JSON string"""
        if isinstance(self.BACKEND_CORS_ORIGINS, str):
            try:
                return json.loads(self.BACKEND_CORS_ORIGINS)
            except json.JSONDecodeError:
                return [origin.strip() for origin in self.BACKEND_CORS_ORIGINS.split(',')]
        return self.BACKEND_CORS_ORIGINS
    
    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "allow"  # Allow extra fields from .env

settings = Settings()

# Override CORS origins if needed
settings.BACKEND_CORS_ORIGINS = settings.parse_cors_origins()