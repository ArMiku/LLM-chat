"""DeepSeek LLM provider."""

from langchain_openai import ChatOpenAI
from typing import Any
from libs.llm.base import LLMProvider


class DeepSeekProvider(LLMProvider):
    """DeepSeek LLM provider using OpenAI-compatible API."""

    provider_name = "deepseek"

    def __init__(self, api_key: str, api_base: str = "https://api.deepseek.com/v1") -> None:
        """
        Initialize DeepSeek provider.

        Args:
            api_key: DeepSeek API key
            api_base: DeepSeek API base URL
        """
        super().__init__(api_key, api_base)

    def create_chat_model(
        self,
        model: str = "deepseek-chat",
        streaming: bool = True,
        temperature: float = 0.7,
        callbacks: list[Any] | None = None,
        **kwargs: dict[str, str],
    ) -> ChatOpenAI:
        """
        Create DeepSeek chat model.

        Args:
            model: Model name
            streaming: Enable streaming
            temperature: Temperature parameter
            callbacks: Optional list of LangChain callbacks (e.g., LangfuseHandler)
            **kwargs: Additional parameters

        Returns:
            ChatOpenAI: LangChain chat model
        """
        return ChatOpenAI(
            model=model,
            openai_api_key=self.api_key,
            openai_api_base=self.api_base,
            streaming=streaming,
            temperature=temperature,
            callbacks=callbacks,
            **kwargs,
        )

    def get_supported_models(self) -> list[str]:
        """
        Get supported DeepSeek models.

        Returns:
            list[str]: List of model names
        """
        return [
            "deepseek-chat",
            "deepseek-coder",
        ]
