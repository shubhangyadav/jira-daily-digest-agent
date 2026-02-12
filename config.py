"""Configuration management for Jira Daily Digest Agent."""

import os
import sys
from pathlib import Path
from typing import List
from dotenv import load_dotenv

# Load environment variables from .env file in the same directory as this script
_config_dir = Path(__file__).parent
load_dotenv(dotenv_path=_config_dir / '.env', override=True)


class Config:
    """Application configuration loaded from environment variables."""

    # Required Jira settings
    JIRA_BASE_URL: str = os.getenv("JIRA_BASE_URL", "")
    JIRA_EMAIL: str = os.getenv("JIRA_EMAIL", "")
    JIRA_API_TOKEN: str = os.getenv("JIRA_API_TOKEN", "")
    JIRA_PROJECT_KEY: str = os.getenv("JIRA_PROJECT_KEY", "")  # Single project (backward compat)

    # Multi-project support (backward compatible)
    JIRA_PROJECT_KEYS: List[str] = []  # Populated after initialization

    # Optional Jira settings
    JIRA_DONE_STATES: List[str] = [
        s.strip() for s in os.getenv("JIRA_DONE_STATES", "Done,Closed,Resolved").split(",")
    ]
    JIRA_TODO_STATES: List[str] = [
        s.strip().lower() for s in os.getenv("JIRA_TODO_STATES", "to do,backlog,open,new").split(",")
    ]
    JIRA_IN_PROGRESS_STATES: List[str] = [
        s.strip().lower() for s in os.getenv("JIRA_IN_PROGRESS_STATES", "in progress,in review,in development").split(",")
    ]

    # Sprint risk thresholds (configurable with current defaults)
    RISK_HIGH_TODO_DAYS: int = int(os.getenv("RISK_HIGH_TODO_DAYS", "3"))
    RISK_HIGH_IN_PROGRESS_DAYS: int = int(os.getenv("RISK_HIGH_IN_PROGRESS_DAYS", "2"))
    RISK_MEDIUM_TODO_DAYS: int = int(os.getenv("RISK_MEDIUM_TODO_DAYS", "5"))
    RISK_MEDIUM_IN_PROGRESS_DAYS: int = int(os.getenv("RISK_MEDIUM_IN_PROGRESS_DAYS", "3"))

    # AI API - OpenAI or Anthropic
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
    AI_PROVIDER: str = os.getenv("AI_PROVIDER", "openai")  # "openai" or "anthropic"

    # AI model configuration (configurable with current defaults)
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    ANTHROPIC_MODEL: str = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-20250514")
    AI_MAX_TOKENS: int = int(os.getenv("AI_MAX_TOKENS", "4096"))
    AI_TEMPERATURE: float = float(os.getenv("AI_TEMPERATURE", "0.7"))

    # SMTP settings
    SMTP_EMAIL: str = os.getenv("SMTP_EMAIL", "")
    SMTP_PASSWORD: str = os.getenv("SMTP_PASSWORD", "")
    SMTP_TO: List[str] = [
        s.strip() for s in os.getenv("SMTP_TO", "").split(",") if s.strip()
    ]

    # Optional settings
    LOOKBACK_DAYS: int = int(os.getenv("LOOKBACK_DAYS", "1"))

    @classmethod
    def get_ai_credentials(cls) -> tuple[str, str]:
        """Get API key and model for configured AI provider."""
        if cls.AI_PROVIDER == "openai":
            return cls.OPENAI_API_KEY, cls.OPENAI_MODEL
        return cls.ANTHROPIC_API_KEY, cls.ANTHROPIC_MODEL

    @classmethod
    def validate(cls, require_ai: bool = True, require_email: bool = True) -> None:
        """
        Validate that required configuration is present.

        Args:
            require_ai: Whether to require Anthropic API key
            require_email: Whether to require SMTP credentials

        Raises:
            SystemExit: If required configuration is missing
        """
        missing = []

        # Always required
        if not cls.JIRA_BASE_URL:
            missing.append("JIRA_BASE_URL")
        if not cls.JIRA_EMAIL:
            missing.append("JIRA_EMAIL")
        if not cls.JIRA_API_TOKEN:
            missing.append("JIRA_API_TOKEN")
        if not cls.JIRA_PROJECT_KEYS:
            missing.append("JIRA_PROJECT_KEY or JIRA_PROJECT_KEYS")

        # Conditionally required - need at least one AI API key
        if require_ai:
            if cls.AI_PROVIDER == "openai" and not cls.OPENAI_API_KEY:
                missing.append("OPENAI_API_KEY")
            elif cls.AI_PROVIDER == "anthropic" and not cls.ANTHROPIC_API_KEY:
                missing.append("ANTHROPIC_API_KEY")
            elif cls.AI_PROVIDER not in ["openai", "anthropic"]:
                print(f"[ERROR] AI_PROVIDER must be 'openai' or 'anthropic', not '{cls.AI_PROVIDER}'")
                sys.exit(1)

        if require_email:
            if not cls.SMTP_EMAIL:
                missing.append("SMTP_EMAIL")
            if not cls.SMTP_PASSWORD:
                missing.append("SMTP_PASSWORD")
            if not cls.SMTP_TO:
                missing.append("SMTP_TO")

        if missing:
            print("[ERROR] Missing required environment variables:")
            for var in missing:
                print(f"  - {var}")
            print("\nPlease copy .env.example to .env and fill in all required values.")
            sys.exit(1)

        # Validate URL format
        if not cls.JIRA_BASE_URL.startswith("http"):
            print("[ERROR] JIRA_BASE_URL must start with http:// or https://")
            sys.exit(1)

        # Remove trailing slash from base URL
        cls.JIRA_BASE_URL = cls.JIRA_BASE_URL.rstrip("/")


# Parse multi-project configuration (backward compatible)
_project_keys_str = os.getenv("JIRA_PROJECT_KEYS", "")
if _project_keys_str:
    # Use JIRA_PROJECT_KEYS if provided
    Config.JIRA_PROJECT_KEYS = [k.strip() for k in _project_keys_str.split(",") if k.strip()]
elif Config.JIRA_PROJECT_KEY:
    # Backward compatibility: use single JIRA_PROJECT_KEY
    Config.JIRA_PROJECT_KEYS = [Config.JIRA_PROJECT_KEY]
else:
    Config.JIRA_PROJECT_KEYS = []


def get_config() -> Config:
    """Get validated configuration instance."""
    return Config
