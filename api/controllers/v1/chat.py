"""Chat and message endpoints."""

import json
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query
from fastapi.responses import StreamingResponse

from configs.config import get_settings
from controllers.dependencies import (
    get_chat_service,
    get_current_user,
    get_enhanced_chat_service,
)
from controllers.schemas.chat import ChatCompletionRequest, MessagesResponse, StopChatResponse
from controllers.schemas.common import ApiResponse
from core.domain.user import User
from libs.langfuse import (
    get_langfuse_client,
    safe_flush,
    safe_start_as_current_span,
    safe_update_span,
    safe_update_trace,
)
from services.chat_service import ChatService
from services.enhanced_chat_service import EnhancedChatService

settings = get_settings()

router = APIRouter(prefix="/chat", tags=["Chat"])


@router.post("/completions")
async def stream_chat(
    request: ChatCompletionRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    enhanced_chat_service: Annotated[EnhancedChatService, Depends(get_enhanced_chat_service)],
) -> StreamingResponse:
    """
    Stream chat completion using SSE with enhanced RAG capabilities.

    Args:
        request: Chat completion request
        current_user: Current authenticated user
        enhanced_chat_service: Enhanced chat service with RAG

    Returns:
        StreamingResponse: SSE stream
    """
    from core.logger import logInfo, logError

    logInfo(
        f"[Enhanced Chat] Received request - user: {current_user.username}, "
        f"conversation_id: {request.conversation_id}, query: {request.query[:50]}, "
        f"datasets: {len(request.inputs.dataset_ids)}"
    )

    async def event_generator():
        """Generate SSE events with immediate flush."""
        langfuse = None

        try:
            # Initialize Langfuse tracing for this request
            if settings.LANGFUSE_ENABLED:
                langfuse = get_langfuse_client()
            span_context = safe_start_as_current_span(
                langfuse,
                name="chat_completion",
                input={
                    "query": request.query,
                    "model": request.model,
                    "dataset_ids": request.inputs.dataset_ids,
                },
            )
            with span_context as span:
                safe_update_trace(
                    span,
                    user_id=current_user.id,
                    session_id=request.conversation_id or str(uuid.uuid4()),
                    metadata={
                        "username": current_user.username,
                        "enable_reasoning": request.inputs.enable_reasoning,
                        "enable_search": request.inputs.enable_search,
                    },
                )

                try:
                    async for event in enhanced_chat_service.stream_chat_with_rag(
                        user_id=current_user.id,
                        conversation_id=request.conversation_id,
                        query=request.query,
                        model=request.model,
                        enable_reasoning=request.inputs.enable_reasoning,
                        enable_search=request.inputs.enable_search,
                        dataset_ids=request.inputs.dataset_ids,
                        auto_generate_name=request.auto_generate_name,
                        langfuse_client=langfuse,
                    ):
                        try:
                            event_str = f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
                            yield event_str.encode("utf-8")  # 转为 bytes 避免缓冲
                        except (GeneratorExit, StopAsyncIteration, RuntimeError) as e:
                            # Client disconnected or stream closed - gracefully exit
                            logInfo(f"[Enhanced Chat] Client disconnected: {type(e).__name__}")
                            return
                    safe_update_span(span, output={"status": "completed"})
                except (GeneratorExit, StopAsyncIteration, RuntimeError) as e:
                    # Client disconnected or stream closed
                    logInfo(f"[Enhanced Chat] Stream interrupted: {type(e).__name__}")
                    return
                except Exception as e:
                    safe_update_span(
                        span,
                        output={"status": "error", "error": str(e)},
                    )
                    raise

        except Exception as e:
            from core.logger import logError
            logError(f"[Enhanced Chat] Stream error: {str(e)}")
            try:
                error_event = {"event": "error", "code": 500, "message": str(e)}
                yield f"data: {json.dumps(error_event, ensure_ascii=False)}\n\n".encode()
            except (GeneratorExit, RuntimeError):
                # Client already disconnected
                pass
        finally:
            safe_flush(langfuse)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # 禁用 nginx 缓冲
            "Content-Type": "text/event-stream; charset=utf-8",
        },
    )


@router.get("/messages", response_model=ApiResponse[MessagesResponse])
async def get_messages(
    conversation_id: Annotated[str, Query(description="Conversation ID")],
    current_user: Annotated[User, Depends(get_current_user)],
    chat_service: Annotated[ChatService, Depends(get_chat_service)],
    limit: int = Query(20, description="Number of messages to return"),
    first_id: str | None = Query(None, description="Cursor for pagination"),
) -> ApiResponse[MessagesResponse]:
    """
    Get conversation message history.

    Args:
        conversation_id: Conversation ID
        current_user: Current authenticated user
        chat_service: Chat service
        limit: Number of messages
        first_id: Pagination cursor

    Returns:
        ApiResponse: Message list
    """
    result = chat_service.get_messages(
        conversation_id=conversation_id, user_id=current_user.id, limit=limit, first_id=first_id
    )

    # Convert domain messages to response format
    from controllers.schemas.chat import MessageResponse

    messages_data = [
        MessageResponse(
            id=msg.id,
            conversation_id=msg.conversation_id,
            role=msg.role.value,
            content=msg.content,
            reasoning_content=msg.reasoning_content,
            finish_reason=msg.finish_reason,
            model=msg.model,
            created_at=msg.created_at,
        )
        for msg in result["data"]
    ]

    response_data = MessagesResponse(limit=result["limit"], has_more=result["has_more"], data=messages_data)

    return ApiResponse.success(data=response_data, message="Query successful")


@router.post("/{request_id}/stop", response_model=ApiResponse[StopChatResponse])
async def stop_chat(
    request_id: Annotated[str, Path(description="Request ID")],
    current_user: Annotated[User, Depends(get_current_user)],
    chat_service: Annotated[ChatService, Depends(get_chat_service)],
) -> ApiResponse[StopChatResponse]:
    """
    Stop ongoing chat stream.

    Args:
        request_id: Request ID
        current_user: Current authenticated user
        chat_service: Chat service

    Returns:
        ApiResponse: Success response
    """
    from services.request_tracker import request_tracker
    
    # Use the async request_tracker directly in async context
    success = await request_tracker.stop_request(
        request_id=request_id,
        user_id=current_user.id
    )
    
    if success:
        return ApiResponse.success(data=StopChatResponse(), message="Stopped")
    else:
        return ApiResponse.success(
            data=StopChatResponse(),
            message="Request not found or already completed"
        )
