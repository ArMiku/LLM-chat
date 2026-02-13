"""Chat service for streaming conversations with LLM."""

import asyncio
import logging
import uuid
from datetime import datetime
from typing import AsyncGenerator

from sqlalchemy import desc
from sqlalchemy.orm import Session

from core.domain.message import Message as DomainMessage
from core.domain.message import MessageRole
from libs.dify.client import DifyClient
from libs.langchain.chain_builder import ChainBuilder
from libs.langchain.retriever import DifyRetriever
from models.message import Message as MessageModel
from services.conversation_service import ConversationService
from services.errors import ChatStreamError

logger = logging.getLogger(__name__)


class ChatService:
    """Service for chat and message management."""

    def __init__(
        self,
        db: Session,
        chain_builder: ChainBuilder,
        dify_client: DifyClient,
        conversation_service: ConversationService,
    ) -> None:
        """
        Initialize chat service.

        Args:
            db: Database session
            chain_builder: LangChain chain builder
            dify_client: Dify API client
            conversation_service: Conversation service
        """
        self.db = db
        self.chain_builder = chain_builder
        self.dify = dify_client
        self.conversation_service = conversation_service

    async def stream_chat(
        self,
        user_id: str,
        conversation_id: str | None,
        query: str,
        model: str,
        enable_reasoning: bool,
        enable_search: bool,
        dataset_ids: list[str],
        auto_generate_name: bool = True,
    ) -> AsyncGenerator[dict[str, str], None]:
        """
        Stream chat response using SSE.

        Args:
            user_id: User ID
            conversation_id: Conversation ID (None to create new)
            query: User query
            model: Model name
            enable_reasoning: Enable reasoning mode
            enable_search: Enable search mode
            dataset_ids: Dataset IDs for retrieval
            auto_generate_name: Auto-generate conversation name

        Yields:
            dict: SSE event data

        Raises:
            ChatStreamError: If streaming fails
        """
        from core.logger import logInfo, logError
        
        request_id = str(uuid.uuid4())
        message_id = str(uuid.uuid4())

        logInfo(
            f"Stream chat request - user_id: {user_id}, conversation_id: {conversation_id}, "
            f"query: {query[:100]}, model: {model}, enable_reasoning: {enable_reasoning}"
        )

        try:
            # Create or get conversation
            if not conversation_id:
                # Auto-generate name from first 50 chars of query
                conv_name = query[:50] if auto_generate_name else "New Conversation"
                conversation = self.conversation_service.create_conversation(user_id=user_id, name=conv_name)
                conversation_id = conversation.id
            else:
                # Verify conversation exists and belongs to user
                conversation = self.conversation_service.get_conversation(conversation_id, user_id)

            # Save user message
            user_message_id = str(uuid.uuid4())
            self._save_message(
                message_id=user_message_id,
                conversation_id=conversation_id,
                user_id=user_id,
                role=MessageRole.USER,
                content=query,
                model=model,
                enable_reasoning=enable_reasoning,
                enable_search=enable_search,
                dataset_ids=dataset_ids,
            )

            # Build retriever and chain
            retriever = DifyRetriever(dify_client=self.dify, dataset_ids=dataset_ids, top_k=5)

            chain = self.chain_builder.build_rag_chain(
                retriever=retriever,
                model=model,
                enable_reasoning=enable_reasoning,
                enable_search=enable_search,
                conversation_id=conversation_id,
            )

            # Get chat history for multi-turn conversation
            chat_history = self._get_chat_history(conversation_id)

            # Stream response
            full_answer = ""
            reasoning_content = ""
            chunk_index = 0

            async for chunk in self._stream_chain_response(chain, query, chat_history):
                chunk_type = chunk.get("type", "answer")
                content = chunk.get("content", "")

                if chunk_type == "answer":
                    full_answer += content
                    # OpenAI 兼容格式
                    yield {
                        "id": str(chunk_index),
                        "choices": [
                            {
                                "index": chunk_index,
                                "delta": {
                                    "content": content,
                                    "role": "assistant"
                                }
                            }
                        ],
                        "created": int(datetime.now().timestamp()),
                        "model": model,
                        "conversation_id": conversation_id,
                        "message_id": message_id,
                    }
                    chunk_index += 1
                elif chunk_type == "reasoning":
                    reasoning_content += content
                    yield {
                        "id": str(chunk_index),
                        "choices": [
                            {
                                "index": chunk_index,
                                "delta": {
                                    "reasoning": content,
                                    "role": "assistant"
                                }
                            }
                        ],
                        "created": int(datetime.now().timestamp()),
                        "model": model,
                    }
                    chunk_index += 1

            # Save assistant message
            self._save_message(
                message_id=message_id,
                conversation_id=conversation_id,
                user_id=user_id,
                role=MessageRole.ASSISTANT,
                content=full_answer,
                reasoning_content=reasoning_content if reasoning_content else None,
                finish_reason="stop",
                model=model,
                enable_reasoning=enable_reasoning,
                enable_search=enable_search,
                dataset_ids=dataset_ids,
            )

            # Update conversation timestamp
            self.conversation_service.update_conversation_timestamp(conversation_id)

            from core.logger import logInfo
            logInfo(
                f"Stream chat completed - request_id: {request_id}, conversation_id: {conversation_id}, "
                f"message_id: {message_id}, answer_length: {len(full_answer)}"
            )

            # Send completion event (OpenAI 兼容格式)
            yield {
                "id": "done",
                "choices": [
                    {
                        "index": chunk_index,
                        "delta": {},
                        "finish_reason": "stop"
                    }
                ],
                "created": int(datetime.now().timestamp()),
                "model": model,
                "conversation_id": conversation_id,
                "message_id": message_id,
                "usage": {
                    "prompt_tokens": 0,
                    "completion_tokens": 0,
                    "total_tokens": 0
                }
            }

        except Exception as e:
            from core.logger import logError
            logError(f"Stream chat error - request_id: {request_id}, error: {str(e)}")
            yield {
                "id": "error",
                "error": {
                    "message": str(e),
                    "type": "server_error",
                    "code": 500
                }
            }

    async def _stream_chain_response(
        self, chain: object, query: str, chat_history: list[tuple[str, str]]
    ) -> AsyncGenerator[dict[str, str], None]:
        """
        Stream response from LangChain.

        Args:
            chain: LangChain runnable chain
            query: User query
            chat_history: Chat history as list of (user, assistant) tuples

        Yields:
            dict: Chunk data with type and content
        """
        from core.logger import logInfo
        import sys
        
        try:
            chunk_count = 0
            # Stream response using LCEL
            async for chunk in chain.astream({"question": query, "chat_history": chat_history}):
                chunk_count += 1
                # Handle different chunk types
                if hasattr(chunk, "content"):
                    content = chunk.content
                    if content:
                        logInfo(f"[Stream] Chunk {chunk_count}: {len(content)} chars")
                        yield {"type": "answer", "content": content}
                        # 强制刷新标准输出
                        sys.stdout.flush()
                else:
                    # Fallback for string chunks
                    logInfo(f"[Stream] Chunk {chunk_count}: string type")
                    yield {"type": "answer", "content": str(chunk)}
                    sys.stdout.flush()
            
            logInfo(f"[Stream] Total chunks: {chunk_count}")

        except Exception as e:
            raise ChatStreamError(f"Failed to stream response: {str(e)}")

    def get_messages(
        self, conversation_id: str, user_id: str, limit: int = 20, first_id: str | None = None
    ) -> dict[str, object]:
        """
        Get conversation messages with pagination.

        Args:
            conversation_id: Conversation ID
            user_id: User ID (for permission check)
            limit: Number of messages to return
            first_id: Cursor for pagination (return messages before this ID)

        Returns:
            dict: Paginated message data
        """
        # Verify conversation belongs to user
        self.conversation_service.get_conversation(conversation_id, user_id)

        # Build query
        query = self.db.query(MessageModel).filter(MessageModel.conversation_id == conversation_id)

        # Apply cursor pagination if first_id provided
        if first_id:
            first_message = self.db.query(MessageModel).filter(MessageModel.id == first_id).first()
            if first_message:
                query = query.filter(MessageModel.created_at < first_message.created_at)

        # Order by created_at descending and limit
        query = query.order_by(desc(MessageModel.created_at)).limit(limit + 1)

        messages = query.all()

        # Check if there are more messages
        has_more = len(messages) > limit
        if has_more:
            messages = messages[:limit]

        # Convert to domain models
        domain_messages = [self._to_domain(msg) for msg in messages]

        return {"limit": limit, "has_more": has_more, "data": domain_messages}

    def stop_chat(self, request_id: str, user_id: str) -> bool:
        """
        Stop ongoing chat stream.

        This method marks the request as stopped in the RequestTracker.
        The streaming generator will check this flag and stop yielding events.

        Args:
            request_id: Request ID to stop
            user_id: User ID for authorization

        Returns:
            True if the request was found and marked for stopping, False otherwise
        """
        import asyncio
        from services.request_tracker import request_tracker

        try:
            # Run the async stop method in sync context
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                result = loop.run_until_complete(
                    request_tracker.stop_request(request_id, user_id)
                )
                return result
            finally:
                loop.close()
        except Exception as e:
            logger.error(f"Error stopping chat: {e}")
            return False

    def _save_message(
        self,
        message_id: str,
        conversation_id: str,
        user_id: str,
        role: MessageRole,
        content: str,
        model: str,
        enable_reasoning: bool,
        enable_search: bool,
        dataset_ids: list[str],
        reasoning_content: str | None = None,
        finish_reason: str | None = None,
    ) -> None:
        """
        Save message to database.

        Args:
            message_id: Message ID
            conversation_id: Conversation ID
            user_id: User ID
            role: Message role
            content: Message content
            reasoning_content: Reasoning content (optional)
            finish_reason: Finish reason (optional)
            model: Model name
            enable_reasoning: Reasoning enabled
            enable_search: Search enabled
            dataset_ids: Dataset IDs
        """
        now = int(datetime.now().timestamp())

        message = MessageModel(
            id=message_id,
            conversation_id=conversation_id,
            user_id=user_id,
            role=role.value,
            content=content,
            reasoning_content=reasoning_content,
            finish_reason=finish_reason,
            model=model,
            enable_reasoning=enable_reasoning,
            enable_search=enable_search,
            dataset_ids=dataset_ids,
            created_at=now,
        )

        self.db.add(message)
        self.db.commit()

    def _get_chat_history(self, conversation_id: str, limit: int = 10) -> list[tuple[str, str]]:
        """
        Get chat history for multi-turn conversation.

        Args:
            conversation_id: Conversation ID
            limit: Maximum number of message pairs to retrieve

        Returns:
            list: Chat history as list of (user_message, assistant_message) tuples
        """
        # Query recent messages ordered by creation time
        messages = (
            self.db.query(MessageModel)
            .filter(MessageModel.conversation_id == conversation_id)
            .order_by(MessageModel.created_at.asc())
            .limit(limit * 2)  # Get pairs of messages
            .all()
        )

        # Pair user and assistant messages
        chat_history = []
        i = 0
        while i < len(messages) - 1:
            if messages[i].role == MessageRole.USER.value and messages[i + 1].role == MessageRole.ASSISTANT.value:
                chat_history.append((messages[i].content, messages[i + 1].content))
                i += 2
            else:
                i += 1

        return chat_history

    def _to_domain(self, message: MessageModel) -> DomainMessage:
        """
        Convert database model to domain model.

        Args:
            message: Message database model

        Returns:
            DomainMessage: Message domain model
        """
        return DomainMessage(
            id=message.id,
            conversation_id=message.conversation_id,
            user_id=message.user_id,
            role=MessageRole(message.role),
            content=message.content,
            reasoning_content=message.reasoning_content,
            finish_reason=message.finish_reason,
            model=message.model,
            enable_reasoning=message.enable_reasoning,
            enable_search=message.enable_search,
            dataset_ids=message.dataset_ids or [],
            created_at=message.created_at,
        )
