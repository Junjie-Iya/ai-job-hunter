"""OpenAI-compatible LLM provider (supports DeepSeek, OpenAI, Qwen, etc.)"""
from typing import List, Optional
from openai import OpenAI
from loguru import logger

from .base import LLMProvider, Message, LLMResponse


class OpenAIProvider(LLMProvider):
    """OpenAI-compatible provider using OpenAI SDK"""

    def __init__(
        self,
        api_key: str,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
    ):
        """Initialize OpenAI-compatible provider

        Args:
            api_key: API key
            base_url: Base URL for API endpoint (e.g., https://api.deepseek.com/v1)
            model: Model name (e.g., deepseek-chat, gpt-4, qwen-max)
        """
        super().__init__(api_key, base_url, model)

        # Initialize OpenAI client with custom base URL if provided
        client_kwargs = {"api_key": api_key}
        if base_url:
            client_kwargs["base_url"] = base_url

        self.client = OpenAI(**client_kwargs)
        logger.info(f"Initialized OpenAI-compatible provider: base_url={base_url}, model={model}")

    def chat(
        self,
        messages: List[Message],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        json_mode: bool = False,
    ) -> LLMResponse:
        """Send chat completion request

        Args:
            messages: List of chat messages
            temperature: Sampling temperature (0-2)
            max_tokens: Maximum tokens to generate
            json_mode: Whether to enforce JSON output format

        Returns:
            LLM response
        """
        try:
            # Convert messages to dict format
            message_dicts = [{"role": msg.role, "content": msg.content} for msg in messages]

            # Build request parameters
            request_params = {
                "model": self.model,
                "messages": message_dicts,
                "temperature": temperature,
            }

            if max_tokens:
                request_params["max_tokens"] = max_tokens

            # Enable JSON mode if requested
            if json_mode:
                request_params["response_format"] = {"type": "json_object"}

            # Make API call
            logger.debug(f"Sending chat completion request: {len(messages)} messages")
            response = self.client.chat.completions.create(**request_params)

            # Extract response
            content = response.choices[0].message.content
            if len(content) == 0:
                content = response.choices[0].message.reasoning

            special_markers = [
                "<｜begin▁of▁sentence｜>",
                "<|begin_of_sentence|>",
                "<|end_of_sentence|>",
            ]
            for marker in special_markers:
                content = content.split(marker)[0].strip()
            content = content.strip().removeprefix("```json").removesuffix("```").strip()
            usage = {
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens,
            } if response.usage else None

            logger.debug(f"Received response: {len(content)} chars, usage={usage}")

            return LLMResponse(
                content=content,
                usage=usage,
                model=response.model,
            )

        except Exception as e:
            logger.error(f"LLM API call failed: {e}")
            raise
