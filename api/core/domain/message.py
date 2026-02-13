"""Message domain model."""

from enum import Enum


class MessageRole(str, Enum):
    """Message role enumeration."""

    USER = "user"
    ASSISTANT = "assistant"


class Message:
    """Message domain model."""

    def __init__(
        self,
        id: str,
        conversation_id: str,
        user_id: str,
        role: MessageRole,
        content: str,
        created_at: int,
        reasoning_content: str | None = None,
        finish_reason: str | None = None,
        model: str | None = None,
        enable_reasoning: bool = False,
        enable_search: bool = False,
        dataset_ids: list[str] | None = None,
    ):
        self.id = id
        self.conversation_id = conversation_id
        self.user_id = user_id
        self.role = role
        self.content = content
        self.reasoning_content = reasoning_content
        self.finish_reason = finish_reason
        self.model = model
        self.enable_reasoning = enable_reasoning
        self.enable_search = enable_search
        self.dataset_ids = dataset_ids or []
        self.created_at = created_at

    def __repr__(self) -> str:
        return f"Message(id={self.id}, role={self.role})"
