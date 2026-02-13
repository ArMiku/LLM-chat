"""Conversation management endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status

from controllers.dependencies import get_conversation_service, get_current_user
from controllers.schemas.common import ApiResponse
from controllers.schemas.conversation import (
    ConversationResponse,
    DeleteConversationResponse,
    RenameConversationRequest,
)
from core.domain.user import User
from core.errors import ConversationNotFoundError
from services.conversation_service import ConversationService

router = APIRouter(prefix="/conversations", tags=["Conversation"])


@router.get("", response_model=ApiResponse[list[ConversationResponse]])
async def list_conversations(
    current_user: Annotated[User, Depends(get_current_user)],
    conversation_service: Annotated[ConversationService, Depends(get_conversation_service)],
    keyword: str | None = Query(None, description="Search keyword"),
) -> ApiResponse[list[ConversationResponse]]:
    """
    Get user's conversation list.

    Args:
        current_user: Current authenticated user
        conversation_service: Conversation service
        keyword: Search keyword (optional)

    Returns:
        ApiResponse: List of conversations
    """
    conversations = conversation_service.list_conversations(user_id=current_user.id, keyword=keyword)

    response_data = [
        ConversationResponse(
            id=conv.id, name=conv.name, created_at=conv.created_at, updated_at=conv.updated_at
        )
        for conv in conversations
    ]

    return ApiResponse.success(data=response_data, message="Query successful")


@router.post("/{conversation_id}/name", response_model=ApiResponse[ConversationResponse])
async def rename_conversation(
    conversation_id: Annotated[str, Path(description="Conversation ID")],
    request: RenameConversationRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    conversation_service: Annotated[ConversationService, Depends(get_conversation_service)],
) -> ApiResponse[ConversationResponse]:
    """
    Rename a conversation.

    Args:
        conversation_id: Conversation ID
        request: Rename request
        current_user: Current authenticated user
        conversation_service: Conversation service

    Returns:
        ApiResponse: Updated conversation

    Raises:
        HTTPException: If conversation not found
    """
    try:
        conversation = conversation_service.rename_conversation(
            conversation_id=conversation_id, user_id=current_user.id, name=request.name
        )

        response_data = ConversationResponse(
            id=conversation.id, name=conversation.name, created_at=conversation.created_at, updated_at=conversation.updated_at
        )

        return ApiResponse.success(data=response_data, message="Rename successful")
    except ConversationNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.delete("/{conversation_id}", response_model=ApiResponse[DeleteConversationResponse])
async def delete_conversation(
    conversation_id: Annotated[str, Path(description="Conversation ID")],
    current_user: Annotated[User, Depends(get_current_user)],
    conversation_service: Annotated[ConversationService, Depends(get_conversation_service)],
) -> ApiResponse[DeleteConversationResponse]:
    """
    Delete a conversation.

    Args:
        conversation_id: Conversation ID
        current_user: Current authenticated user
        conversation_service: Conversation service

    Returns:
        ApiResponse: Success response

    Raises:
        HTTPException: If conversation not found
    """
    try:
        conversation_service.delete_conversation(conversation_id=conversation_id, user_id=current_user.id)
        return ApiResponse.success(data=DeleteConversationResponse(), message="Delete successful")
    except ConversationNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
