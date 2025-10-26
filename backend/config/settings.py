"""
Application settings and configuration
"""
from pydantic_settings import BaseSettings
from typing import Optional
import os


class Settings(BaseSettings):
    """Application settings"""
    
    # App info
    app_name: str = "Fast TrendStock API"
    app_version: str = "0.1.0"
    
    # API settings
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_prefix: str = "/api/v1"
    
    # CORS settings
    cors_origins: list[str] = ["http://localhost:3000", "http://localhost:8501"]
    cors_credentials: bool = True
    cors_methods: list[str] = ["*"]
    cors_headers: list[str] = ["*"]
    
    # Data paths
    cache_dir: str = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "cache")
    data_dir: str = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "datas")
    log_dir: str = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "logs")
    
    # Watchlist settings
    watchlist_file: str = os.path.join(cache_dir, "watchlists", "watchlists.json")
    
    # Environment
    environment: str = "development"
    debug: bool = True
    
    # API Keys (optional, from .env)
    fmp_api_key: Optional[str] = None
    dart_api_key: Optional[str] = None
    ibd_username: Optional[str] = None
    ibd_password: Optional[str] = None
    pythonpath: Optional[str] = None
    
    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "ignore"  # Ignore extra fields


# Global settings instance
settings = Settings()
