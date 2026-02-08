from typing import Optional
from backend.config import settings
from .openai_provider import OpenAIProvider
from .base import AIProvider


def get_provider(api_key: Optional[str] = None) -> AIProvider:
    key = api_key or settings.api_key
    if not key:
        raise ValueError(
            "No OpenAI API key found. Set OPENAI_API_KEY in .env or pass api_key in the request."
        )
    return OpenAIProvider(api_key=key)
