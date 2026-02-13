"""Anthropic LLM provider."""

from langchain_anthropic import ChatAnthropic
from typing import Any
from libs.llm.base import LLMProvider


class AnthropicProvider(LLMProvider):
    """Anthropic LLM provider."""

    provider_name = "anthropic"

    def __init__(self, api_key: str, **kwargs: dict[str, str]) -> None:
        """
        Initialize Anthropic provider.

        Args:
            api_key: Anthropic API key
            **kwargs: Additional configuration
        """
        super().__init__(api_key, None, **kwargs)

    def create_chat_model(
        self,
        model: str = "claude-3-opus-20240229",
        streaming: bool = True,
        temperature: float = 0.7,
        callbacks: list[Any] | None = None,
        **kwargs: dict[str, str],
    ) -> ChatAnthropic:
        """
        Create Anthropic chat model.

        Args:
            model: Model name
            streaming: Enable streaming
            temperature: Temperature parameter
            callbacks: Optional list of LangChain callbacks (e.g., LangfuseHandler)
            **kwargs: Additional parameters

        Returns:
            ChatAnthropic: LangChain chat model
        """
        return ChatAnthropic(
            model=model,
            anthropic_api_key=self.api_key,
            streaming=streaming,
            temperature=temperature,
            callbacks=callbacks,
            **kwargs,
        )

    def get_supported_models(self) -> list[str]:
        """
        Get supported Anthropic models.

        Returns:
            list[str]: List of model names
        """
        return [
            "claude-3-opus-20240229",
            "claude-3-sonnet-20240229",
            "claude-3-haiku-20240307",
        ]
