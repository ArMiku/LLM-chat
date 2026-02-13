"""OpenAI LLM provider."""

from langchain_openai import ChatOpenAI
from typing import Any
from libs.llm.base import LLMProvider


class OpenAIProvider(LLMProvider):
    """OpenAI LLM provider."""

    provider_name = "openai"

    def __init__(self, api_key: str, api_base: str | None = None) -> None:
        """
        Initialize OpenAI provider.

        Args:
            api_key: OpenAI API key
            api_base: OpenAI API base URL (optional)
        """
        super().__init__(api_key, api_base)

    def create_chat_model(
        self,
        model: str = "gpt-4",
        streaming: bool = True,
        temperature: float = 0.7,
        callbacks: list[Any] | None = None,
        **kwargs: dict[str, str],
    ) -> ChatOpenAI:
        """
        Create OpenAI chat model.

        Args:
            model: Model name
            streaming: Enable streaming
            temperature: Temperature parameter
            callbacks: Optional list of LangChain callbacks (e.g., LangfuseHandler)
            **kwargs: Additional parameters

        Returns:
            ChatOpenAI: LangChain chat model
        """
        config = {
            "model": model,
            "openai_api_key": self.api_key,
            "streaming": streaming,
            "temperature": temperature,
            "callbacks": callbacks,
            **kwargs,
        }

        if self.api_base:
            config["openai_api_base"] = self.api_base

        return ChatOpenAI(**config)

    def get_supported_models(self) -> list[str]:
        """
        Get supported OpenAI models.

        Returns:
            list[str]: List of model names
        """
        return [
            "gpt-4",
            "gpt-4-turbo",
            "gpt-3.5-turbo",
        ]
