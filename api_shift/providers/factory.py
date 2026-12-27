"""Construct the selected hosted model provider."""

from api_shift.config import MODEL_PROVIDER
from api_shift.providers.base import BaseLLMProvider
from api_shift.providers.gemini_provider import GeminiProvider
from api_shift.providers.groq_provider import GroqProvider


def create_provider(provider_name: str | None = None) -> BaseLLMProvider:
    name = (provider_name or MODEL_PROVIDER).strip().lower()
    if name == "groq":
        return GroqProvider()
    if name == "gemini":
        return GeminiProvider()
    raise ValueError("Provider must be either 'groq' or 'gemini'.")
