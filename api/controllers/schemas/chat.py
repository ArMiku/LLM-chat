"""Chat and message schemas."""

from enum import Enum

from pydantic import BaseModel, Field


class ChatEventType(str, Enum):
    """Chat event types for SSE streaming."""

    MESSAGE = "message"
    AGENT_MESSAGE = "agent_message"
    MESSAGE_END = "message_end"
    ERROR = "error"


class ChatInputs(BaseModel):
    """Chat input configuration."""

    enable_reasoning: bool = Field(False, description="Enable deep thinking mode")
    enable_search: bool = Field(False, description="Enable web search")
    dataset_ids: list[str] = Field(default_factory=list, description="Dataset IDs for retrieval")


class ChatCompletionRequest(BaseModel):
    """Chat completion request."""

    conversation_id: str | None = Field(None, description="Conversation ID (None to create new)")
    query: str = Field(..., min_length=1, description="User query")
    model: str = Field(..., description="Model name")
    response_mode: str = Field("streaming", description="Response mode: streaming or blocking")
    inputs: ChatInputs = Field(default_factory=ChatInputs, description="Chat inputs")
    auto_generate_name: bool = Field(True, description="Auto-generate conversation name")


class ChatEvent(BaseModel):
    """Chat event for SSE streaming."""

    event: ChatEventType
    request_id: str
    conversation_id: str | None = None
    message_id: str | None = None
    answer: str | None = None
    reasoning: str | None = None
    code: int | None = None
    message: str | None = None
    metadata: dict[str, object] | None = None


class MessageResponse(BaseModel):
    """Message response."""

    id: str
    conversation_id: str
    role: str
    content: str
    reasoning_content: str | None = None
    finish_reason: str | None = None
    model: str | None = None
    created_at: int


class MessagesResponse(BaseModel):
    """Messages list response."""

    limit: int
    has_more: bool
    data: list[MessageResponse]


class StopChatResponse(BaseModel):
    """Stop chat response."""

    result: str = "success"
