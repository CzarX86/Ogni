"""
AI Model Factory Module

Centralized factory for creating AI models (OpenAI, DeepSeek) used across the application.
Reduces code duplication and simplifies model configuration.
"""

import os
from dotenv import load_dotenv
from typing import Optional, Tuple
from agno.models.openai import OpenAIChat
from agno.models.deepseek import DeepSeek

# Load environment variables from .env file (defensive loading)
load_dotenv()


def create_ai_model(model_id: Optional[str] = None, provider: Optional[str] = None, raise_on_missing_key: bool = True) -> Tuple[str, Optional[object]]:
    """
    Factory function to create AI model instances.

    Args:
        model_id: Specific model ID (e.g., 'gpt-4o-mini', 'deepseek-chat').
                  If None, uses AI_MODEL_ID env var or defaults.
        provider: Force specific provider ('openai' or 'deepseek').
                  If None, auto-detects from model_id or uses AI_PROVIDER env var.
        raise_on_missing_key: If True, raises ValueError if API key is missing.
                              If False, returns (provider, None) instead.

    Returns:
        Tuple of (provider_name, model_instance) or (provider_name, None) if key missing and not raising.

    Raises:
        ValueError: If provider is invalid or (API key missing and raise_on_missing_key=True).
    """
    # Determine provider
    if provider:
        provider = provider.lower()
    elif model_id and "deepseek" in model_id.lower():
        provider = "deepseek"
    else:
        provider = os.getenv("AI_PROVIDER", "openai").lower()

    if provider not in ["openai", "deepseek"]:
        raise ValueError(f"Unsupported AI provider: {provider}")

    # Get model_id
    if not model_id:
        if provider == "deepseek":
            model_id = os.getenv("AI_MODEL_ID", "deepseek-chat")
        else:
            model_id = os.getenv("AI_MODEL_ID", "gpt-4o-mini")

    # Get API key and create model
    if provider == "deepseek":
        api_key = os.getenv("DEEPSEEK_API_KEY")
        if not api_key:
            if raise_on_missing_key:
                raise ValueError("DEEPSEEK_API_KEY environment variable is required for DeepSeek")
            else:
                return provider, None
        model = DeepSeek(id=model_id, api_key=api_key)
    else:  # openai
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            if raise_on_missing_key:
                raise ValueError("OPENAI_API_KEY environment variable is required for OpenAI")
            else:
                return provider, None
        model = OpenAIChat(id=model_id, api_key=api_key)

    return provider, model
