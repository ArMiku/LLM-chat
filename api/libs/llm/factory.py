"""LLM factory for creating LLM instances."""

from langchain.chat_models.base import BaseChatModel
from typing import Any
from libs.llm.anthropic import AnthropicProvider
from libs.llm.base import LLMProvider
from libs.llm.deepseek import DeepSeekProvider
from libs.llm.openai import OpenAIProvider


class LLMFactory:
    """Factory for creating and managing LLM providers."""

    def __init__(self, config: dict[str, str]) -> None:
        """
        Initialize LLM factory.

        Args:
            config: Configuration dictionary with API keys
        """
        self.config = config
        self.providers: dict[str, LLMProvider] = {}
        self._init_providers()

    def _init_providers(self) -> None:
        """Initialize all configured providers."""
        # DeepSeek
        if self.config.get("DEEPSEEK_API_KEY"):
            self.providers["deepseek"] = DeepSeekProvider(
                api_key=self.config["DEEPSEEK_API_KEY"],
                api_base=self.config.get("DEEPSEEK_API_BASE", "https://api.deepseek.com/v1"),
            )

        # OpenAI
        if self.config.get("OPENAI_API_KEY"):
            self.providers["openai"] = OpenAIProvider(
                api_key=self.config["OPENAI_API_KEY"], api_base=self.config.get("OPENAI_API_BASE")
            )

        # Anthropic
        if self.config.get("ANTHROPIC_API_KEY"):
            self.providers["anthropic"] = AnthropicProvider(api_key=self.config["ANTHROPIC_API_KEY"])

    def create_llm(
        self,
        model: str,
        streaming: bool = True,
        temperature: float = 0.7,
        callbacks: list[Any] | None = None,
        **kwargs: dict[str, str],
    ) -> BaseChatModel:
        """
        Create LLM instance based on model name.

        Args:
            model: Model name (e.g., "deepseek-chat", "gpt-4")
            streaming: Enable streaming output
            temperature: Temperature parameter
            callbacks: Optional list of LangChain callbacks (e.g., LangfuseHandler)
            **kwargs: Additional model parameters

        Returns:
            BaseChatModel: LangChain chat model instance

        Raises:
            ValueError: If model is not supported or provider not configured
        """
        provider = self._get_provider_for_model(model)

        if not provider:
            raise ValueError(f"Model '{model}' is not supported or provider not configured")

        return provider.create_chat_model(
            model=model,
            streaming=streaming,
            temperature=temperature,
            callbacks=callbacks,
            **kwargs
        )

    def _get_provider_for_model(self, model: str) -> LLMProvider | None:
        """
        Get provider for a specific model.

        Args:
            model: Model name

        Returns:
            LLMProvider | None: Provider instance or None if not found
        """
        # Check exact match first
        for provider in self.providers.values():
            if model in provider.get_supported_models():
                return provider

        # Try prefix matching
        if model.startswith("deepseek"):
            return self.providers.get("deepseek")
        elif model.startswith("gpt"):
            return self.providers.get("openai")
        elif model.startswith("claude"):
            return self.providers.get("anthropic")

        return None

    def get_available_models(self) -> dict[str, list[str]]:
        """
        Get all available models grouped by provider.

        Returns:
            dict[str, list[str]]: Dictionary of provider names to model lists
        """
        return {provider_name: provider.get_supported_models() for provider_name, provider in self.providers.items()}

    def get_default_model(self) -> str:
        """
        Get default model from configuration.

        Returns:
            str: Default model name
        """
        return self.config.get("DEFAULT_MODEL", "deepseek-chat")
