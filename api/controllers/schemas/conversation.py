"""Conversation management schemas."""

from pydantic import BaseModel, Field


class ConversationResponse(BaseModel):
    """Conversation response."""

    id: str
    name: str
    created_at: int
    updated_at: int


class RenameConversationRequest(BaseModel):
    """Rename conversation request."""

    name: str = Field(..., min_length=1, max_length=200, description="New conversation name")


class DeleteConversationResponse(BaseModel):
    """Delete conversation response."""

    result: str = "success"
