"""Enhanced chat service with full RAG capabilities.

This module provides the EnhancedChatService class that integrates
the complete RAG flow including query rewriting, Dify retrieval,
and optimized prompt generation.

Langfuse Tracing:
    This service integrates with Langfuse for observability. When enabled,
    it traces:
    - Query rewriting step
    - Knowledge base retrieval
    - Result post-processing
    - LLM generation with token usage and cost

Request Tracking:
    This service integrates with RequestTracker to support stopping
    ongoing streaming requests by request_id. Each streaming response
    is registered with the tracker and periodically checked for stop
    signals.
"""

import logging
import uuid
from collections.abc import AsyncGenerator
from datetime import datetime
from typing import Any

from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langfuse import Langfuse
from sqlalchemy.orm import Session

from configs.config import get_settings
from core.domain.message import MessageRole
from libs.dify.client import DifyClient
from libs.langchain.chain_builder import ChainBuilder
from libs.langchain.rag import (
    DifyRetrievalConfig,
    DifyRetrievalService,
    DifyRetriever,
    EnhancedRAGChain,
    LLMBasedQueryRewriter,
    PromptStrategy,
    RAGConfig,
    RetrievalModelConfig,
    SearchMethod,
)
from libs.langfuse import (
    safe_langfuse_handler,
    safe_start_as_current_span,
    safe_update_span,
    safe_update_trace,
)
from models.message import Message as MessageModel
from services.conversation_service import ConversationService
from services.request_tracker import request_tracker

settings = get_settings()

logger = logging.getLogger(__name__)


class StopChatError(Exception):
    """Exception raised when a chat stream is stopped by the client."""
    pass


class EnhancedChatService:
    """Enhanced chat service with complete RAG workflow.

    Provides:
    - Query rewriting for improved retrieval
    - Dify knowledge base integration
    - Optimized prompt templates with source citation
    - Streaming response generation
    - Request tracking and stopping

    Attributes:
        db: Database session
        dify_client: Dify API client
        chain_builder: LangChain chain builder
        conversation_service: Conversation service
        rag_config: RAG configuration
    """

    def __init__(
        self,
        db: Session,
        chain_builder: ChainBuilder,
        dify_client: DifyClient,
        conversation_service: ConversationService,
        rag_config: dict | None = None,
    ) -> None:
        """Initialize enhanced chat service.

        Args:
            db: Database session
            chain_builder: LangChain chain builder
            dify_client: Dify API client
            conversation_service: Conversation service
            rag_config: Optional RAG configuration dictionary
        """
        self.db = db
        self.dify_client = dify_client
        self.chain_builder = chain_builder
        self.conversation_service = conversation_service

        # Initialize RAG configuration
        self.rag_config = rag_config or {}
        self._rag_service: DifyRetrievalService | None = None

    def _get_rag_service(self) -> DifyRetrievalService:
        """Get or create the RAG service instance.

        Returns:
            DifyRetrievalService instance
        """
        if self._rag_service is None:
            config = DifyRetrievalConfig(
                api_base=self.dify_client.api_base,
                api_key=self.dify_client.api_key,
                default_retrieval_model=RetrievalModelConfig(
                    search_method=SearchMethod.HYBRID_SEARCH,
                    top_k=self.rag_config.get("top_k", 5),
                ),
            )
            self._rag_service = DifyRetrievalService(config)

        return self._rag_service

    def _get_rag_config(self, dataset_ids: list[str]) -> RAGConfig:
        """Get RAG configuration for a request.

        Args:
            dataset_ids: Knowledge base IDs for the request

        Returns:
            RAGConfig instance
        """
        return RAGConfig(
            enable_query_rewrite=self.rag_config.get("enable_query_rewrite", True),
            max_history_turns=self.rag_config.get("max_history_turns", 3),
            top_k_retrieval=self.rag_config.get("top_k", 5),
            score_threshold=self.rag_config.get("score_threshold"),
            prompt_strategy=PromptStrategy(
                self.rag_config.get("prompt_strategy", "citation")
            ),
            enable_postprocessing=self.rag_config.get("enable_postprocessing", True),
            max_context_length=self.rag_config.get("max_context_length", 4000),
        )

    async def _check_stopped(self, request_id: str) -> bool:
        """Check if a request has been stopped.

        Args:
            request_id: The request ID to check

        Returns:
            True if the request has been stopped, False otherwise
        """
        return request_tracker.is_stopped(request_id)

    @staticmethod
    def _build_llm_callbacks(langfuse_client: Langfuse | None) -> list[Any] | None:
        """Build Langfuse callbacks for LLM calls when tracing is enabled."""
        if not langfuse_client:
            return None
        handler = safe_langfuse_handler()
        return [handler] if handler else None

    @staticmethod
    def _build_stream_chunk_event(
        *,
        chunk_index: int,
        content: str,
        model: str,
        conversation_id: str,
        message_id: str,
        request_id: str,
    ) -> dict[str, Any]:
        """Build a streaming chunk event payload in OpenAI-compatible shape."""
        return {
            "id": str(chunk_index),
            "choices": [
                {
                    "index": chunk_index,
                    "delta": {
                        "content": content,
                        "role": "assistant",
                    },
                }
            ],
            "created": int(datetime.now().timestamp()),
            "model": model,
            "conversation_id": conversation_id,
            "message_id": message_id,
            "request_id": request_id,
        }

    @staticmethod
    def _build_stream_done_event(
        *,
        chunk_index: int,
        model: str,
        conversation_id: str,
        message_id: str,
        request_id: str,
    ) -> dict[str, Any]:
        """Build stream completion event payload in OpenAI-compatible shape."""
        return {
            "id": "done",
            "choices": [
                {
                    "index": chunk_index,
                    "delta": {},
                    "finish_reason": "stop",
                }
            ],
            "created": int(datetime.now().timestamp()),
            "model": model,
            "conversation_id": conversation_id,
            "message_id": message_id,
            "request_id": request_id,
        }

    def _save_assistant_response(
        self,
        *,
        message_id: str,
        conversation_id: str,
        user_id: str,
        content: str,
        model: str,
        enable_reasoning: bool,
        enable_search: bool,
        dataset_ids: list[str],
        finish_reason: str,
    ) -> None:
        """Persist assistant response and refresh conversation timestamp."""
        self._save_message(
            message_id=message_id,
            conversation_id=conversation_id,
            user_id=user_id,
            role=MessageRole.ASSISTANT,
            content=content,
            finish_reason=finish_reason,
            model=model,
            enable_reasoning=enable_reasoning,
            enable_search=enable_search,
            dataset_ids=dataset_ids,
        )
        self.conversation_service.update_conversation_timestamp(conversation_id)

    @staticmethod
    def _truncate_answer_for_log(answer: str) -> str:
        """Return a compact representation of long answers for logs."""
        if len(answer) <= 700:
            return answer
        return answer[:500] + "..." + answer[-200:]

    async def stream_chat_with_rag(
        self,
        user_id: str,
        conversation_id: str | None,
        query: str,
        model: str,
        dataset_ids: list[str],
        enable_reasoning: bool = False,
        enable_search: bool = False,
        auto_generate_name: bool = True,
        langfuse_client: Langfuse | None = None,
    ) -> AsyncGenerator[dict[str, str], None]:
        """Stream chat response with enhanced RAG workflow.

        Args:
            user_id: User ID
            conversation_id: Conversation ID (None to create new)
            query: User query
            model: Model name
            dataset_ids: Knowledge base IDs for retrieval
            enable_reasoning: Enable reasoning mode
            enable_search: Enable web search
            auto_generate_name: Auto-generate conversation name
            langfuse_client: Langfuse client instance for tracing

        Yields:
            dict: SSE event data

        Raises:
            StopChatError: If the request is stopped by the client
        """
        from core.logger import logError, logInfo

        request_id = str(uuid.uuid4())
        message_id = str(uuid.uuid4())
        request_registered = False

        try:
            # Create or get conversation (before logging)
            if not conversation_id:
                conv_name = query[:50] if auto_generate_name else "New Conversation"
                conversation = self.conversation_service.create_conversation(
                    user_id=user_id, name=conv_name
                )
                conversation_id = conversation.id
                logInfo(
                    f"Enhanced RAG chat - created conversation_id: {conversation_id} for user_id: {user_id}"
                )
            else:
                conversation = self.conversation_service.get_conversation(
                    conversation_id, user_id
                )

            # Log with resolved conversation_id
            logInfo(
                f"Enhanced RAG chat - user_id: {user_id}, "
                f"conversation_id: {conversation_id}, "
                f"request_id: {request_id}, "
                f"query: {query[:100]}, "
                f"datasets: {len(dataset_ids)}"
            )

            # Register the request with the tracker
            await request_tracker.register_request(
                request_id=request_id,
                user_id=user_id,
                conversation_id=conversation_id,
            )
            request_registered = True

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

            # Get chat history
            chat_history = self._get_chat_history(conversation_id)

            # Check if request has been stopped
            if await self._check_stopped(request_id):
                logger.info(f"Request {request_id} was stopped before processing")
                yield {"event": "stopped", "request_id": request_id}
                return

            # Send initial event with request_id
            yield {
                "event": "request_start",
                "request_id": request_id,
                "conversation_id": conversation_id,
                "message_id": message_id,
            }

            # Check if knowledge bases are selected
            if not dataset_ids:
                # Fall back to basic chat without RAG
                async for event in self._basic_chat(
                    query=query,
                    model=model,
                    chat_history=chat_history,
                    conversation_id=conversation_id,
                    message_id=message_id,
                    user_id=user_id,
                    enable_reasoning=enable_reasoning,
                    enable_search=enable_search,
                    dataset_ids=dataset_ids,
                    langfuse_client=langfuse_client,
                    parent_request_id=request_id,
                ):
                    yield event
                return

            # Check if request has been stopped before RAG processing
            if await self._check_stopped(request_id):
                logger.info(f"Request {request_id} was stopped before RAG processing")
                yield {"event": "stopped", "request_id": request_id}
                return

            span_context = safe_start_as_current_span(
                langfuse_client,
                name="rag_processing",
                input={
                    "query": query,
                    "model": model,
                    "dataset_ids": dataset_ids,
                    "chat_history_length": len(chat_history),
                },
            )
            with span_context as span:
                safe_update_trace(
                    span,
                    user_id=user_id,
                    session_id=conversation_id,
                    metadata={
                        "message_id": message_id,
                        "request_id": request_id,
                        "enable_reasoning": enable_reasoning,
                        "enable_search": enable_search,
                    },
                )

                try:
                    # Create LLM for answer generation
                    callbacks = self._build_llm_callbacks(langfuse_client)
                    llm = self.chain_builder.llm_factory.create_llm(
                        model=model, streaming=True, temperature=0.7,
                        callbacks=callbacks,
                    )

                    # Create RAG configuration
                    rag_config = self._get_rag_config(dataset_ids)

                    # Create query rewriter if enabled
                    query_rewriter = None
                    if rag_config.enable_query_rewrite and rag_config.query_rewrite_llm is None:
                        # Use the same LLM for query rewriting with lower temperature
                        rewrite_llm = self.chain_builder.llm_factory.create_llm(
                            model=model, temperature=0.3
                        )
                        query_rewriter = LLMBasedQueryRewriter(
                            llm=rewrite_llm,
                            max_history_turns=rag_config.max_history_turns,
                        )

                    # Create enhanced RAG chain
                    rag_chain = EnhancedRAGChain(
                        config=rag_config,
                        retriever=DifyRetriever(
                            dify_service=self._get_rag_service(),
                            dataset_ids=dataset_ids,
                            search_method=SearchMethod.HYBRID_SEARCH,
                            top_k=rag_config.top_k_retrieval,
                        ),
                        llm=llm,
                        query_rewriter=query_rewriter,
                        langfuse_client=langfuse_client,
                    )

                    # Process RAG workflow
                    full_answer = ""
                    chunk_index = 0

                    async for event in rag_chain.stream_process(query, chat_history):
                        # Check if request has been stopped
                        if await self._check_stopped(request_id):
                            logger.info(f"Request {request_id} was stopped during generation")
                            if full_answer.strip():
                                self._save_assistant_response(
                                    message_id=message_id,
                                    conversation_id=conversation_id,
                                    user_id=user_id,
                                    content=full_answer,
                                    finish_reason="stopped_by_user",
                                    model=model,
                                    enable_reasoning=enable_reasoning,
                                    enable_search=enable_search,
                                    dataset_ids=dataset_ids,
                                )
                                logInfo(
                                    f"Enhanced RAG chat - partial answer saved for stopped request, "
                                    f"conversation_id: {conversation_id}, message_id: {message_id}, "
                                    f"request_id: {request_id}, answer_length: {len(full_answer)} chars"
                                )
                            yield {"event": "stopped", "request_id": request_id}
                            return

                        event_status = event.get("status", "")

                        if event_status == "completed":
                            # Update span with completion info
                            safe_update_span(
                                span,
                                output={
                                    "answer_length": len(full_answer),
                                    "status": "completed",
                                },
                            )

                            # Save assistant message
                            self._save_assistant_response(
                                message_id=message_id,
                                conversation_id=conversation_id,
                                user_id=user_id,
                                content=full_answer,
                                finish_reason="stop",
                                model=model,
                                enable_reasoning=enable_reasoning,
                                enable_search=enable_search,
                                dataset_ids=dataset_ids,
                            )

                            # Log the complete answer for debugging/monitoring
                            answer_to_log = self._truncate_answer_for_log(full_answer)
                            logInfo(
                                f"Enhanced RAG chat - answer complete for conversation_id: {conversation_id}, "
                                f"message_id: {message_id}, request_id: {request_id}, "
                                f"answer_length: {len(full_answer)} chars, preview: {answer_to_log}"
                            )

                            # Send completion event
                            yield self._build_stream_done_event(
                                chunk_index=chunk_index,
                                model=model,
                                conversation_id=conversation_id,
                                message_id=message_id,
                                request_id=request_id,
                            )

                        elif event_status == "generating":
                            # Stream answer chunks
                            chunk = event.get("chunk", "")
                            if chunk:
                                full_answer += chunk
                                yield self._build_stream_chunk_event(
                                    chunk_index=chunk_index,
                                    content=chunk,
                                    model=model,
                                    conversation_id=conversation_id,
                                    message_id=message_id,
                                    request_id=request_id,
                                )
                                chunk_index += 1

                        elif event_status in ("rewriting", "retrieving"):
                            # Skip intermediate status events for now
                            # Could yield progress events if needed
                            pass
                except Exception as exc:
                    safe_update_span(
                        span,
                        output={"error": str(exc), "status": "error"},
                    )
                    raise

        except Exception as e:
            logError(f"Enhanced chat error: {e}")
            yield {
                "id": "error",
                "error": {
                    "message": str(e),
                    "type": "server_error",
                    "code": 500,
                },
            }
        finally:
            # Always unregister the request
            if request_registered:
                await request_tracker.unregister_request(request_id)

    async def _basic_chat(
        self,
        query: str,
        model: str,
        chat_history: list[tuple[str, str]],
        conversation_id: str,
        message_id: str,
        user_id: str,
        enable_reasoning: bool = False,
        enable_search: bool = False,
        dataset_ids: list[str] | None = None,
        langfuse_client: Langfuse | None = None,
        parent_request_id: str | None = None,
    ) -> AsyncGenerator[dict[str, str], None]:
        """Basic chat without RAG (fallback).

        Args:
            query: User query
            model: Model name
            chat_history: Conversation history
            conversation_id: Conversation ID
            message_id: Message ID
            user_id: User ID
            enable_reasoning: Enable reasoning mode
            enable_search: Enable search mode
            dataset_ids: Dataset IDs for retrieval
            langfuse_client: Langfuse client instance for tracing
            parent_request_id: Parent request ID for stop tracking

        Yields:
            dict: SSE event data

        Raises:
            StopChatError: If the request is stopped by the client
        """
        request_id = parent_request_id or str(uuid.uuid4())

        span_context = safe_start_as_current_span(
            langfuse_client,
            name="basic_chat",
            input={"query": query, "model": model},
        )
        with span_context as span:
            safe_update_trace(
                span,
                user_id=user_id,
                session_id=conversation_id,
            )

            # 直接使用 LLM 生成回答，不构建 RAG 链
            callbacks = self._build_llm_callbacks(langfuse_client)
            llm = self.chain_builder.llm_factory.create_llm(
                model=model, streaming=True, temperature=0.7,
                callbacks=callbacks,
            )

            # 构建简单的对话格式
            if enable_reasoning:
                system_prompt = """You are a helpful assistant with deep thinking capabilities.
Think step by step and provide detailed reasoning for your answer."""
            else:
                system_prompt = "You are a helpful assistant."

            prompt = ChatPromptTemplate.from_messages([
                ("system", system_prompt),
                MessagesPlaceholder(variable_name="chat_history"),
                ("human", "{question}"),
            ])

            # 格式化对话历史为消息对象
            formatted_history = []
            for human, ai in chat_history:
                formatted_history.append(HumanMessage(content=human))
                formatted_history.append(AIMessage(content=ai))

            chunk_index = 0
            full_answer = ""

            try:
                async for chunk in (prompt | llm).astream(
                    {
                        "question": query,
                        "chat_history": formatted_history,
                    }
                ):
                    # Check if request has been stopped
                    if parent_request_id and await self._check_stopped(parent_request_id):
                        logger.info(f"Request {parent_request_id} was stopped during basic chat")
                        if full_answer.strip():
                            self._save_assistant_response(
                                message_id=message_id,
                                conversation_id=conversation_id,
                                user_id=user_id,
                                content=full_answer,
                                finish_reason="stopped_by_user",
                                model=model,
                                enable_reasoning=enable_reasoning,
                                enable_search=enable_search,
                                dataset_ids=dataset_ids or [],
                            )
                            self.conversation_service.update_conversation_timestamp(
                                conversation_id
                            )
                            logger.info(
                                f"Basic chat - partial answer saved for stopped request, "
                                f"conversation_id: {conversation_id}, message_id: {message_id}, "
                                f"request_id: {request_id}, answer_length: {len(full_answer)} chars"
                            )
                        yield {"event": "stopped", "request_id": parent_request_id}
                        return

                    # 安全获取内容
                    try:
                        content = chunk.content
                    except AttributeError:
                        content = str(chunk) if chunk else ""

                    if content:
                        full_answer += content

                        yield self._build_stream_chunk_event(
                            chunk_index=chunk_index,
                            content=content,
                            model=model,
                            conversation_id=conversation_id,
                            message_id=message_id,
                            request_id=request_id,
                        )
                        chunk_index += 1

                # Update span with completion info
                safe_update_span(span, output={"answer_length": len(full_answer)})

                # Save assistant message
                self._save_assistant_response(
                    message_id=message_id,
                    conversation_id=conversation_id,
                    user_id=user_id,
                    content=full_answer,
                    finish_reason="stop",
                    model=model,
                    enable_reasoning=enable_reasoning,
                    enable_search=enable_search,
                    dataset_ids=dataset_ids or [],
                )

                # Log the complete answer for debugging/monitoring
                answer_to_log = self._truncate_answer_for_log(full_answer)
                logger.info(
                    f"Basic chat - answer complete for conversation_id: {conversation_id}, "
                    f"message_id: {message_id}, request_id: {request_id}, "
                    f"answer_length: {len(full_answer)} chars, preview: {answer_to_log}"
                )

                # Completion event
                yield self._build_stream_done_event(
                    chunk_index=chunk_index,
                    model=model,
                    conversation_id=conversation_id,
                    message_id=message_id,
                    request_id=request_id,
                )

            except (GeneratorExit, StopAsyncIteration):
                # Client disconnected or stream closed - gracefully exit
                logger.info(f"Basic chat - client disconnected for request {request_id}")
                return
            except Exception as e:
                logger.exception(f"Basic chat error: {e}")
                safe_update_span(span, output={"error": str(e)})
                try:
                    yield {
                        "id": "error",
                        "error": {
                            "message": str(e),
                            "type": "server_error",
                            "code": 500,
                        },
                    }
                except (GeneratorExit, RuntimeError):
                    # Client already disconnected
                    pass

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
        """Save message to database.

        Args:
            message_id: Message ID
            conversation_id: Conversation ID
            user_id: User ID
            role: Message role
            content: Message content
            model: Model name
            enable_reasoning: Reasoning enabled
            enable_search: Search enabled
            dataset_ids: Dataset IDs
            reasoning_content: Reasoning content (optional)
            finish_reason: Finish reason (optional)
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

    def _get_chat_history(
        self, conversation_id: str, limit: int = 10
    ) -> list[tuple[str, str]]:
        """Get chat history for multi-turn conversation.

        Args:
            conversation_id: Conversation ID
            limit: Maximum number of message pairs

        Returns:
            List of (user_message, assistant_message) tuples
        """
        messages = (
            self.db.query(MessageModel)
            .filter(MessageModel.conversation_id == conversation_id)
            .order_by(MessageModel.created_at.asc())
            .limit(limit * 2)
            .all()
        )

        chat_history = []
        i = 0
        while i < len(messages) - 1:
            if (
                messages[i].role == MessageRole.USER.value
                and messages[i + 1].role == MessageRole.ASSISTANT.value
            ):
                chat_history.append(
                    (messages[i].content, messages[i + 1].content)
                )
                i += 2
            else:
                i += 1

        return chat_history
