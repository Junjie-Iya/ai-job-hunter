"""LLM provider factory"""
from typing import Optional
from loguru import logger

from .base import LLMProvider
from .openai_provider import OpenAIProvider


def get_llm_provider(
    provider: str,
    api_key: str,
    base_url: Optional[str] = None,
    model: Optional[str] = None,
) -> LLMProvider:
    """Factory function to get LLM provider

    Args:
        provider: Provider name (deepseek, openai, qwen, etc.)
        api_key: API key
        base_url: Base URL for API endpoint
        model: Model name

    Returns:
        LLM provider instance

    Raises:
        ValueError: If provider is not supported
    """
    provider = provider.lower()

    # Map provider names to their configurations
    provider_configs = {
        "deepseek": {
            "base_url": base_url or "https://api.deepseek.com/v1",
            "model": model or "deepseek-chat",
        },
        "openai": {
            "base_url": base_url,  # Uses OpenAI default if not provided
            "model": model or "gpt-4",
        },
        "qwen": {
            "base_url": base_url or "https://dashscope.aliyuncs.com/compatible-mode/v1",
            "model": model or "qwen-max",
        },
    }

    if provider not in provider_configs:
        raise ValueError(
            f"Unsupported provider: {provider}. "
            f"Supported providers: {', '.join(provider_configs.keys())}"
        )

    config = provider_configs[provider]
    logger.info(f"Creating LLM provider: {provider}")

    # All providers currently use OpenAI-compatible SDK
    return OpenAIProvider(
        api_key=api_key,
        base_url=config["base_url"],
        model=config["model"],
    )
