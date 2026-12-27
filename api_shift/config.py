"""Application configuration loaded from environment variables."""

import os

from dotenv import load_dotenv

load_dotenv()

MODEL_PROVIDER = os.getenv("MODEL_PROVIDER", "groq").strip().lower()
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash").strip()
MAX_OUTPUT_TOKENS = int(os.getenv("MAX_OUTPUT_TOKENS", "4096"))
TEMPERATURE = float(os.getenv("TEMPERATURE", "0.1"))


def get_required_env(name: str) -> str:
    """Read a required environment variable and fail with a useful message."""
    value = os.getenv(name, "").strip()
    if not value:
        raise ValueError(
            f"Missing {name}. Add it to your .env file and restart Streamlit."
        )
    return value
