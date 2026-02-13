"""Service layer exceptions."""


class ServiceError(Exception):
    """Base exception for service layer."""

    pass


class DifyAPIError(ServiceError):
    """Dify API call failed."""

    pass


class LLMProviderError(ServiceError):
    """LLM provider error."""

    pass


class ChatStreamError(ServiceError):
    """Chat streaming error."""

    pass
