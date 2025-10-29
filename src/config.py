"""Configuration management for the application"""
import os
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv
from loguru import logger

# Load environment variables
load_dotenv()

class Config:
    """Application configuration"""

    # LLM Configuration
    LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "deepseek")
    LLM_API_KEY: str = os.getenv("LLM_API_KEY", "")
    LLM_BASE_URL: Optional[str] = os.getenv("LLM_BASE_URL", "https://api.deepseek.com/v1")
    LLM_MODEL: str = os.getenv("LLM_MODEL", "deepseek-chat")

    # LinkedIn Configuration
    LINKEDIN_COOKIE_FILE: Optional[str] = os.getenv("LINKEDIN_COOKIE_FILE", "")  # Path to cookie.json
    LINKEDIN_COOKIE: str = os.getenv("LINKEDIN_COOKIE", "")  # Fallback: single li_at cookie
    LINKEDIN_HEADLESS: bool = os.getenv("LINKEDIN_HEADLESS", "true").lower() == "true"  # Run browser in headless mode

    # Form Filling Configuration
    ENABLE_FORM_FILL: bool = os.getenv("ENABLE_FORM_FILL", "false").lower() == "true"  # Enable auto form filling
    FORM_CONFIG_PATH: Optional[str] = os.getenv("FORM_CONFIG_PATH", "")  # Path to form config JSON
    AUTO_SUBMIT_FORM: bool = os.getenv("AUTO_SUBMIT_FORM", "false").lower() == "true"  # Auto submit form after filling

    # Screenshot Configuration
    AUTO_SAVE_SCREENSHOTS: bool = os.getenv("AUTO_SAVE_SCREENSHOTS", "true").lower() == "true"  # Auto-save job card screenshots
    SCREENSHOT_LANGUAGE: str = os.getenv("SCREENSHOT_LANGUAGE", "en")  # Language for screenshots: en or zh

    # Application Settings
    DEBUG: bool = os.getenv("DEBUG", "false").lower() == "true"
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    # Web Interface
    WEB_HOST: str = os.getenv("WEB_HOST", "0.0.0.0")
    WEB_PORT: int = int(os.getenv("WEB_PORT", "5555"))

    # Data Paths
    BASE_DIR: Path = Path(__file__).parent.parent
    DATA_DIR: Path = BASE_DIR / os.getenv("DATA_DIR", "data")
    RESUME_DIR: Path = BASE_DIR / os.getenv("RESUME_DIR", "data/resumes")
    PROFILE_DIR: Path = BASE_DIR / os.getenv("PROFILE_DIR", "data/profiles")
    JOBS_DIR: Path = BASE_DIR / os.getenv("JOBS_DIR", "data/jobs")

    @classmethod
    def validate(cls):
        """Validate required configuration"""
        if not cls.LLM_API_KEY:
            logger.warning("LLM_API_KEY not set")

        if not cls.LINKEDIN_COOKIE_FILE and not cls.LINKEDIN_COOKIE:
            logger.warning("Neither LINKEDIN_COOKIE_FILE nor LINKEDIN_COOKIE is set")

        # Ensure data directories exist
        cls.RESUME_DIR.mkdir(parents=True, exist_ok=True)
        cls.PROFILE_DIR.mkdir(parents=True, exist_ok=True)
        cls.JOBS_DIR.mkdir(parents=True, exist_ok=True)

        logger.info(f"Config loaded: provider={cls.LLM_PROVIDER}, model={cls.LLM_MODEL}")

# Validate configuration on import
Config.validate()
