"""Domain exceptions."""


class DomainError(Exception):
    """Base exception for domain layer."""

    pass


class UserNotFoundError(DomainError):
    """User not found exception."""

    pass


class UserAlreadyExistsError(DomainError):
    """User already exists exception."""

    pass


class ConversationNotFoundError(DomainError):
    """Conversation not found exception."""

    pass


class MessageNotFoundError(DomainError):
    """Message not found exception."""

    pass


class AuthenticationError(DomainError):
    """Authentication failed exception."""

    pass


class InvalidCredentialsError(AuthenticationError):
    """Invalid credentials exception."""

    pass


class TokenExpiredError(AuthenticationError):
    """Token expired exception."""

    pass


class InvalidTokenError(AuthenticationError):
    """Invalid token exception."""

    pass
