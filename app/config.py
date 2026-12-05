from pydantic_settings import BaseSettings
from typing import List, Optional


class Settings(BaseSettings):
    # Application
    APP_NAME: str = "DetachMe Backend"
    DEBUG: bool = False
    ENVIRONMENT: str = "development"  # development | testing | production
    SECRET_KEY: str = "change-me-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30

    # Database
    DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/detachme"
    SQLALCHEMY_ECHO: bool = False

    # CORS - comma-separated list in env, e.g. CORS_ORIGINS=http://localhost:3000
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:3001"

    # Gmail OAuth
    GMAIL_CLIENT_ID: Optional[str] = None
    GMAIL_CLIENT_SECRET: Optional[str] = None
    GMAIL_REDIRECT_URI: str = "http://localhost:3000/settings"
    GMAIL_SCOPES: List[str] = ["https://www.googleapis.com/auth/gmail.readonly"]

    # Encryption key for OAuth tokens at rest (Fernet key). Falls back to SECRET_KEY-derived key.
    TOKEN_ENCRYPTION_KEY: Optional[str] = None

    # JWT
    JWT_ISSUER: str = "detachme-backend"

    # Redis (optional - reserved for future background job infra)
    REDIS_URL: Optional[str] = None

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True

    @property
    def gmail_oauth_configured(self) -> bool:
        """True when real Google OAuth credentials are present."""
        return bool(self.GMAIL_CLIENT_ID and self.GMAIL_CLIENT_SECRET)

    @property
    def cors_origin_list(self) -> List[str]:
        if isinstance(self.CORS_ORIGINS, list):
            return self.CORS_ORIGINS
        return [s.strip() for s in str(self.CORS_ORIGINS).split(",") if s.strip()]


settings = Settings()
