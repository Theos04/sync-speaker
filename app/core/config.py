from pydantic_settings import BaseSettings
from typing import Optional, List
import secrets

class Settings(BaseSettings):
    # Application
    APP_NAME: str = "Sync Speakers"
    DEBUG: bool = False
    ENVIRONMENT: str = "production"
    
    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    WORKERS: int = 4
    
    # Security
    SECRET_KEY: str = secrets.token_urlsafe(32)
    CORS_ORIGINS: List[str] = ["https://yourdomain.com"]
    ALLOWED_HOSTS: List[str] = ["yourdomain.com"]
    
    # Redis
    REDIS_URL: str = "redis://redis:6379/0"
    REDIS_MAX_CONNECTIONS: int = 10
    
    # WebSocket
    WS_MAX_SIZE: int = 1024 * 1024  # 1MB
    WS_PING_INTERVAL: int = 20
    WS_PING_TIMEOUT: int = 20
    
    # Room Settings
    MAX_ROOMS: int = 1000
    ROOM_CODE_LENGTH: int = 6
    ROOM_TIMEOUT: int = 3600  # 1 hour
    MAX_CLIENTS_PER_ROOM: int = 50
    
    # Audio
    MAX_AUDIO_SIZE: int = 50 * 1024 * 1024  # 50MB
    ALLOWED_AUDIO_TYPES: List[str] = ["audio/mpeg", "audio/wav", "audio/ogg"]
    
    # Rate Limiting
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_PERIOD: int = 60
    
    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()
