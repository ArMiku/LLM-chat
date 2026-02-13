"""LLM provider base class."""

from abc import ABC, abstractmethod

from langchain.chat_models.base import BaseChatModel
from typing import Any

class LLMProvider(ABC):
    """Abstract base class for LLM providers."""

    provider_name: str

    def __init__(self, api_key: str, api_base: str | None = None, **kwargs: dict[str, str]) -> None:
        """
        Initialize LLM provider.

        Args:
            api_key: API key for the provider
            api_base: Base URL for API (optional)
            **kwargs: Additional configuration
        """
        self.api_key = api_key
        self.api_base = api_base
        self.extra_config = kwargs

    @abstractmethod
    def create_chat_model(
        self,
        model: str,
        streaming: bool = True,
        temperature: float = 0.7,
        callbacks: list[Any] | None = None,
        **kwargs: dict[str, str],
    ) -> BaseChatModel:
        """
        Create a chat model instance.

        Args:
            model: Model name
            streaming: Enable streaming output
            temperature: Temperature parameter
            callbacks: Optional list of LangChain callbacks
            **kwargs: Additional model parameters

        Returns:
            BaseChatModel: LangChain chat model instance
        """
        pass

    @abstractmethod
    def get_supported_models(self) -> list[str]:
        """
        Get list of supported models.

        Returns:
            list[str]: List of model names
        """
        pass

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(provider={self.provider_name})"
