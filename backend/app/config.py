"""
Configuration Management for AI Assessment System

This module handles all configuration and environment variables using Pydantic Settings.
Pydantic Settings provides:
1. Type safety - variables are automatically validated
2. Auto-completion in IDEs
3. Clear error messages if required variables are missing
4. Default values for optional settings

Why separate configuration?
- Centralized configuration management
- Easy to switch between development/staging/production
- Secure handling of sensitive data (loaded from .env)
- Validates configuration at startup (fails fast if misconfigured)

Usage:
    from app.config import get_settings
    settings = get_settings()
    print(settings.MONGODB_URI)
"""

from functools import lru_cache
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application Settings
    
    All settings are loaded from environment variables or .env file.
    Required settings will cause startup failure if missing.
    Optional settings have defaults defined.
    """
    
    # =========================================================================
    # Application Configuration
    # =========================================================================
    APP_ENV: str = "development"  # development, staging, production
    DEBUG: bool = True            # Enable debug mode (detailed error messages)
    API_PORT: int = 8000          # Port to run the server
    API_HOST: str = "0.0.0.0"     # Host address (0.0.0.0 = accept from anywhere)
    LOG_LEVEL: str = "INFO"       # Logging level: DEBUG, INFO, WARNING, ERROR, CRITICAL
    
    # =========================================================================
    # MongoDB Configuration
    # =========================================================================
    MONGODB_URI: str                    # REQUIRED: MongoDB connection string
    DATABASE_NAME: str = "ai_assessment_system"  # Database name
    
    # Why MongoDB?
    # - Flexible schema (perfect for evolving data structures)
    # - JSON-native storage (matches our API responses)
    # - Easy to scale horizontally
    # - No complex migrations during development
    
    # =========================================================================
    # AWS S3 Configuration
    # =========================================================================
    AWS_ACCESS_KEY_ID: str              # REQUIRED: AWS access key
    AWS_SECRET_ACCESS_KEY: str          # REQUIRED: AWS secret key
    AWS_REGION: str = "us-east-1"       # AWS region for S3 bucket
    S3_BUCKET_NAME: str                 # REQUIRED: S3 bucket name
    
    # S3 Folder Structure (will be created automatically)
    S3_QUESTION_PAPERS_FOLDER: str = "question-papers"
    S3_ANSWER_KEYS_FOLDER: str = "answer-keys"
    S3_SUBMISSIONS_FOLDER: str = "student-submissions"
    S3_EXTRACTED_PAGES_FOLDER: str = "extracted-pages"
    
    # Why S3?
    # - Scalable storage (no server disk space issues)
    # - High durability (99.999999999% - "eleven nines")
    # - Cost-effective (pay only for what you use)
    # - Accessible from anywhere
    
    # =========================================================================
    # OpenAI Configuration
    # =========================================================================
    OPENAI_API_KEY: str                 # REQUIRED: OpenAI API key
    GPT_MODEL: str = "gpt-4o"           # Model for vision analysis (gpt-4o, gpt-4o-mini, gpt-4-turbo)
    GPT_MAX_TOKENS: int = 4096          # Maximum tokens in response
    GPT_TEMPERATURE: float = 0.2        # Lower = consistent, Higher = creative
    
    # =========================================================================
    # Poppler Configuration (for PDF processing)
    # =========================================================================
    POPPLER_PATH: str = None            # Path to Poppler bin directory (Windows only)
    
    # Why GPT-4 Vision?
    # - Superior handwriting recognition compared to traditional OCR
    # - Understands context and layout
    # - Single API for extraction + evaluation
    # - Returns structured JSON directly
    
    # Temperature explanation:
    # - 0.0: Deterministic, same input = same output
    # - 0.2: Mostly consistent (good for evaluation)
    # - 1.0: Balanced creativity
    # - 2.0: Highly creative/random
    
    # =========================================================================
    # Processing Configuration
    # =========================================================================
    MAX_PAGES_PER_STUDENT: int = 20     # Maximum pages in student submission
    MAX_FILE_SIZE_MB: int = 50          # Maximum upload file size in MB
    PROCESSING_TIMEOUT_SECONDS: int = 300  # Background processing timeout (5 min)
    
    # Why limits?
    # - Prevent abuse and excessive costs
    # - Ensure reasonable processing times
    # - Protect server resources
    
    # =========================================================================
    # Retry Configuration
    # =========================================================================
    MAX_RETRIES: int = 3                # Maximum retry attempts for API calls
    RETRY_DELAY_SECONDS: int = 2        # Delay between retries
    
    # Why retry logic?
    # - External APIs can be temporarily unavailable
    # - Network issues are common
    # - Increases reliability without manual intervention
    
    # =========================================================================
    # Security Configuration (Future Implementation)
    # =========================================================================
    SECRET_KEY: Optional[str] = None    # For JWT token generation (future)
    ALLOWED_ORIGINS: str = "*"          # CORS allowed origins (comma-separated)
    
    # Note: For production, set specific allowed origins:
    # ALLOWED_ORIGINS="https://yourdomain.com,https://app.yourdomain.com"
    
    # =========================================================================
    # Pydantic Settings Configuration
    # =========================================================================
    model_config = SettingsConfigDict(
        env_file=".env",                # Load from .env file
        env_file_encoding="utf-8",      # UTF-8 encoding
        case_sensitive=True,            # Environment variables are case-sensitive
        extra="ignore"                  # Ignore extra environment variables
    )
    
    # =========================================================================
    # Computed Properties
    # =========================================================================
    @property
    def is_development(self) -> bool:
        """Check if running in development mode"""
        return self.APP_ENV == "development"
    
    @property
    def is_production(self) -> bool:
        """Check if running in production mode"""
        return self.APP_ENV == "production"
    
    @property
    def max_file_size_bytes(self) -> int:
        """Convert max file size from MB to bytes"""
        return self.MAX_FILE_SIZE_MB * 1024 * 1024
    
    @property
    def s3_base_url(self) -> str:
        """Get S3 base URL for the bucket"""
        return f"https://{self.S3_BUCKET_NAME}.s3.{self.AWS_REGION}.amazonaws.com"


# ============================================================================
# Settings Instance
# ============================================================================

@lru_cache()
def get_settings() -> Settings:
    """
    Get application settings (cached)
    
    Using @lru_cache decorator ensures settings are loaded only once
    and reused throughout the application lifecycle.
    
    Why cache?
    - Settings don't change during runtime
    - Avoid repeated file I/O operations
    - Better performance
    
    Usage:
        settings = get_settings()
        print(settings.MONGODB_URI)
    
    Returns:
        Settings: Application settings instance
    
    Raises:
        ValidationError: If required environment variables are missing
    """
    return Settings()


# ============================================================================
# Validation on Import
# ============================================================================
# This will validate settings when the module is imported
# If any required variables are missing, the application won't start
# This is intentional - "fail fast" principle

try:
    _settings = get_settings()
    print(f"✓ Configuration loaded successfully")
    print(f"✓ Environment: {_settings.APP_ENV}")
    print(f"✓ Debug Mode: {_settings.DEBUG}")
    print(f"✓ Database: {_settings.DATABASE_NAME}")
    print(f"✓ S3 Bucket: {_settings.S3_BUCKET_NAME}")
    print(f"✓ GPT Model: {_settings.GPT_MODEL}")
except Exception as e:
    print(f"✗ Configuration Error: {e}")
    print(f"✗ Please check your .env file")
    raise

