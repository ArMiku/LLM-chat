"""Enhanced RAG chain orchestration.

This module provides the EnhancedRAGChain class that orchestrates
the complete RAG flow including query rewriting, retrieval,
post-processing, and answer generation.

Langfuse Tracing:
    When langfuse_client is provided, this module creates detailed
    traces for each step of the RAG workflow:
    - Query rewriting (if enabled)
    - Knowledge base retrieval
    - Result post-processing
    - LLM generation with token tracking
"""

import logging
from collections.abc import AsyncGenerator
from libs.langfuse import (
    safe_start_as_current_generation,
    safe_start_as_current_span,
    safe_update_span,
)
from dataclasses import dataclass, field
from typing import Any

from langchain_core.documents import Document
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables import Runnable
from langfuse import Langfuse

from .dify_retriever import DifyRetriever
from .dify_service import DifyRetrievalService
from .postprocessor import ProcessedRetrievalResult, RetrievalPostProcessor
from .prompt_templates import (
    PromptContext,
    PromptStrategy,
    PromptTemplateManager,
)
from .query_rewriter import LLMBasedQueryRewriter, QueryRewriter

logger = logging.getLogger(__name__)


@dataclass
class RAGConfig:
    """Configuration for the RAG chain.

    Attributes:
        enable_query_rewrite: Whether to enable query rewriting.
        query_rewrite_llm: LLM for query rewriting.
        max_history_turns: Maximum conversation turns for rewriting.
        top_k_retrieval: Number of top results to retrieve.
        score_threshold: Minimum relevance score threshold.
        prompt_strategy: Prompt strategy to use.
        enable_postprocessing: Whether to enable result post-processing.
        max_context_length: Maximum context length for prompts.
    """
    enable_query_rewrite: bool = True
    query_rewrite_llm: Runnable | None = None
    max_history_turns: int = 3
    top_k_retrieval: int = 5
    score_threshold: float | None = None
    prompt_strategy: PromptStrategy = PromptStrategy.CITATION
    enable_postprocessing: bool = True
    max_context_length: int = 4000


@dataclass
class RAGResult:
    """Result from RAG processing.

    Attributes:
        original_query: The original user query.
        rewritten_query: The rewritten query (if applicable).
        retrieved_documents: List of retrieved documents.
        processed_result: Post-processed result.
        sources: List of source identifiers.
        answer: The generated answer.
        success: Whether processing was successful.
        error: Error message if failed.
        metadata: Additional metadata.
    """
    original_query: str
    rewritten_query: str | None
    retrieved_documents: list[Document]
    processed_result: ProcessedRetrievalResult | None
    sources: list[str]
    answer: str
    success: bool
    error: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


class EnhancedRAGChain:
    """Enhanced RAG chain for knowledge base question answering.

    Orchestrates the complete RAG workflow:
    1. Query rewriting (optional)
    2. Knowledge base retrieval
    3. Result post-processing
    4. Prompt generation
    5. LLM answer generation

    Attributes:
        config: RAG configuration.
        retriever: Document retriever.
        llm: Language model for answer generation.
        prompt_manager: Prompt template manager.
        query_rewriter: Query rewriting component.
        post_processor: Result post-processor.
        langfuse_client: Langfuse client for tracing.

    Example:
        >>> chain = EnhancedRAGChain.from_config(
        ...     config=RAGConfig(),
        ...     dify_service=service,
        ...     llm=llm,
        ...     dataset_ids=["ds-1", "ds-2"]
        ... )
        >>> result = await chain.process(
        ...     query="How to authenticate?",
        ...     chat_history=[("Hi", "Hello!")]
        ... )
    """

    def __init__(
        self,
        config: RAGConfig,
        retriever: DifyRetriever,
        llm: Runnable,
        prompt_manager: PromptTemplateManager | None = None,
        query_rewriter: QueryRewriter | None = None,
        post_processor: RetrievalPostProcessor | None = None,
        langfuse_client: Langfuse | None = None,
    ) -> None:
        """Initialize the enhanced RAG chain.

        Args:
            config: RAG configuration.
            retriever: Document retriever.
            llm: Language model.
            prompt_manager: Optional prompt template manager.
            query_rewriter: Optional query rewriter.
            post_processor: Optional result post-processor.
            langfuse_client: Optional Langfuse client for tracing.
        """
        self.config = config
        self.retriever = retriever
        self.llm = llm
        self.prompt_manager = prompt_manager or PromptTemplateManager(
            default_strategy=config.prompt_strategy
        )
        self.query_rewriter = query_rewriter
        self.post_processor = post_processor or RetrievalPostProcessor(
            max_content_length=config.max_context_length
        )
        self.langfuse_client = langfuse_client

    @classmethod
    def from_config(
        cls,
        config: RAGConfig,
        dify_service: DifyRetrievalService,
        llm: Runnable,
        dataset_ids: list[str],
    ) -> "EnhancedRAGChain":
        """Create RAG chain from configuration.

        Args:
            config: RAG configuration.
            dify_service: Dify retrieval service.
            llm: Language model.
            dataset_ids: List of knowledge base IDs.

        Returns:
            Initialized EnhancedRAGChain instance.
        """
        # Create retriever
        retriever = DifyRetriever(
            dify_service=dify_service,
            dataset_ids=dataset_ids,
            search_method=dify_service.default_retrieval_model.search_method
            if dify_service.default_retrieval_model
            else None,
            top_k=config.top_k_retrieval,
            score_threshold=config.score_threshold,
        )

        # Create query rewriter
        query_rewriter = None
        if config.enable_query_rewrite and config.query_rewrite_llm:
            query_rewriter = LLMBasedQueryRewriter(
                llm=config.query_rewrite_llm,
                max_history_turns=config.max_history_turns,
            )

        return cls(
            config=config,
            retriever=retriever,
            llm=llm,
            prompt_manager=PromptTemplateManager(
                default_strategy=config.prompt_strategy
            ),
            query_rewriter=query_rewriter,
        )

    async def process(
        self,
        query: str,
        chat_history: list[tuple[str, str]] | None = None,
    ) -> RAGResult:
        """Process the RAG workflow synchronously.

        Args:
            query: User query.
            chat_history: Conversation history.

        Returns:
            RAG processing result.
        """
        try:
            # Step 1: Query rewriting
            rewritten_query = await self._rewrite_query(
                query, chat_history
            )

            # Step 2: Knowledge base retrieval
            retrieved_docs = await self._retrieve(rewritten_query)

            # Step 3: Result post-processing
            processed = None
            sources = []
            context_content = ""

            if self.config.enable_postprocessing and retrieved_docs:
                processed = self.post_processor.process(
                    retrieved_docs, rewritten_query or query
                )
                sources = processed.sources
                context_content = processed.content
            else:
                sources = [
                    doc.metadata.get("document_name", "")
                    or doc.metadata.get("source", "")
                    for doc in retrieved_docs
                ]
                context_content = "\n\n".join(
                    doc.page_content for doc in retrieved_docs
                )

            # Step 4: Prompt generation
            prompt_messages = self.prompt_manager.format_prompt(
                strategy=self.config.prompt_strategy,
                context=PromptContext(
                    retrieved_content=context_content,
                    sources=sources,
                    chat_history=chat_history or [],
                    original_query=query,
                    rewritten_query=rewritten_query,
                ),
            )

            # Step 5: LLM answer generation
            answer = await self._generate_answer(prompt_messages)

            return RAGResult(
                original_query=query,
                rewritten_query=rewritten_query,
                retrieved_documents=retrieved_docs,
                processed_result=processed,
                sources=sources,
                answer=answer,
                success=True,
                metadata={
                    "docs_count": len(retrieved_docs),
                    "has_context": len(context_content) > 0,
                },
            )

        except Exception as e:
            logger.exception("RAG processing failed")
            return RAGResult(
                original_query=query,
                rewritten_query=None,
                retrieved_documents=[],
                processed_result=None,
                sources=[],
                answer="抱歉，处理您的问题时遇到了错误。请稍后再试。",
                success=False,
                error=str(e),
            )

    async def stream_process(
        self,
        query: str,
        chat_history: list[tuple[str, str]] | None = None,
    ) -> AsyncGenerator[dict[str, Any], None]:
        """Process the RAG workflow with streaming.

        Args:
            query: User query.
            chat_history: Conversation history.

        Yields:
            Dictionary containing status and data.
        """
        try:
            # Send start signal
            yield {"status": "started", "query": query}

            # Step 1: Query rewriting with tracing
            yield {"status": "rewriting", "message": "正在优化您的问题..."}

            rewrite_client = (
                self.langfuse_client
                if self.config.enable_query_rewrite and self.query_rewriter
                else None
            )
            rewrite_span_context = safe_start_as_current_span(
                rewrite_client,
                name="query_rewriting",
                input={"original_query": query},
            )
            with rewrite_span_context as rewrite_span:
                rewritten_query = await self._rewrite_query(query, chat_history)
                safe_update_span(
                    rewrite_span,
                    output={"rewritten_query": rewritten_query},
                )

            yield {
                "status": "rewritten",
                "rewritten_query": rewritten_query,
            }

            # Step 2: Retrieval with tracing
            yield {"status": "retrieving", "message": "正在检索知识库..."}

            retrieve_span_context = safe_start_as_current_span(
                self.langfuse_client,
                name="knowledge_retrieval",
                input={"query": rewritten_query or query},
            )
            with retrieve_span_context as retrieve_span:
                retrieved_docs = await self._retrieve(rewritten_query)
                safe_update_span(
                    retrieve_span,
                    output={
                        "docs_count": len(retrieved_docs),
                        "docs": [
                            {
                                "score": doc.metadata.get("score", None),
                                "document_id": doc.metadata.get("document_id", ""),
                                "document_name": doc.metadata.get("document_name", ""),
                                "content": doc.page_content,  # Limit to 500 chars for trace
                            }
                            for doc in retrieved_docs[:5]  # Limit to 5 for trace
                        ],
                    },
                )

            yield {
                "status": "retrieved",
                "docs_count": len(retrieved_docs),
            }

            # Step 3: Post-processing
            if self.config.enable_postprocessing and retrieved_docs:
                processed = self.post_processor.process(
                    retrieved_docs, rewritten_query
                )
                context = processed.content
                sources = processed.sources
            else:
                context = "\n\n".join(doc.page_content for doc in retrieved_docs)
                sources = [
                    doc.metadata.get("document_name", "")
                    or doc.metadata.get("source", "")
                    for doc in retrieved_docs
                ]

            yield {
                "status": "processed",
                "context_length": len(context),
                "sources": sources,
            }

            # Step 4-5: Generate answer using LCEL
            yield {"status": "generating", "message": "正在生成回答..."}

            # 使用 LCEL 语法构建链
            # 构建 prompt 模板
            system_message = self._get_system_message()
            prompt_template = ChatPromptTemplate.from_messages([
                ("system", system_message),
                MessagesPlaceholder(variable_name="chat_history"),
                ("human", "{original_query}"),
            ])

            # 格式化对话历史
            formatted_history = []
            for human, ai in (chat_history or []):
                formatted_history.append(HumanMessage(content=human))
                formatted_history.append(AIMessage(content=ai))

            # 构建输入
            input_dict = {
                "retrieved_content": context,
                "sources_list": "\n".join(sources) if sources else "无",
                "chat_history_formatted": self._format_chat_history(chat_history or []),
                "original_query": query,
                "knowledge_base_names": [],
                "metadata": {},
                "chat_history": formatted_history,
            }

            # Create generation span for LLM call
            generate_span_context = safe_start_as_current_generation(
                self.langfuse_client,
                name="llm_generation",
                model=self.llm.model_name if hasattr(self.llm, "model_name") else "unknown",
                input=input_dict["original_query"],
            )
            with generate_span_context as generate_span:
                full_response = ""
                async for chunk in (prompt_template | self.llm).astream(input_dict):
                    # 安全获取内容
                    try:
                        content = chunk.content
                    except AttributeError:
                        content = str(chunk) if chunk else ""

                    if content:
                        full_response += content
                        yield {
                            "status": "generating",
                            "chunk": content,
                        }

                # Update generation span with output
                safe_update_span(generate_span, output=full_response)

            yield {"status": "completed"}

        except Exception as e:
            logger.exception("Streaming RAG processing failed")
            yield {
                "status": "error",
                "error": str(e),
                "message": "处理过程中出现错误",
            }

    async def _rewrite_query(
        self,
        query: str,
        chat_history: list[tuple[str, str]] | None,
    ) -> str:
        """Execute query rewriting.

        Args:
            query: Original query.
            chat_history: Conversation history.

        Returns:
            Rewritten query.
        """
        if not self.config.enable_query_rewrite or not self.query_rewriter:
            return query

        rewritten = await self.query_rewriter.rewrite(
            query=query,
            chat_history=chat_history,
        )

        logger.info(f"Query rewritten: '{query}' -> '{rewritten}'")
        return rewritten

    async def _retrieve(self, query: str) -> list[Document]:
        """Execute knowledge base retrieval.

        Args:
            query: Search query.

        Returns:
            List of retrieved documents.
        """
        docs = await self.retriever.ainvoke(query)
        logger.info(f"Retrieval completed: {len(docs)} documents")
        return docs

    def _get_system_message(self) -> str:
        """Get system message based on prompt strategy.

        Returns:
            System message string.
        """
        strategy = self.config.prompt_strategy

        if strategy == PromptStrategy.CITATION:
            return """你是一个专业的知识助手，请基于提供的知识库内容回答用户的问题。

## 核心原则
- **严格基于上下文**：你的回答必须主要基于提供的知识库内容
- **诚实为本**：如果知识库中没有相关信息，明确告知用户，不要编造
- **引用来源**：在回答中标注信息来源，增强可信度

## 回答格式要求

### 当有相关信息时
使用以下格式组织回答：

1. **直接回答**：用简洁清晰的语言回答问题
2. **关键要点**：列出最重要的 2-3 个要点
3. **来源引用**：标注信息来源

### 当没有相关信息时
> 对不起，我在当前知识库中没有找到与「{original_query}」相关的信息。

## 上下文信息
{retrieved_content}

## 来源列表
{sources_list}"""

        elif strategy == PromptStrategy.DETAILED:
            return """你是一个专业的技术文档助手，请为用户提供详细、全面的回答。

请按照以下结构组织您的回答：

### 1. 核心答案
用 1-2 句话直接回答问题。

### 2. 详细解释
深入解释问题的各个方面。

## 上下文信息
{retrieved_content}"""

        elif strategy == PromptStrategy.CONCISE:
            return """简洁回答用户问题，基于以下知识库内容。

上下文：{retrieved_content}
来源：{sources_list}"""

        else:
            return """你是一个智能助手，请根据提供的上下文信息回答用户的问题。

上下文：{retrieved_content}"""

    def _format_chat_history(self, chat_history: list[tuple[str, str]]) -> str:
        """Format conversation history as text.

        Args:
            chat_history: Conversation history.

        Returns:
            Formatted history string.
        """
        if not chat_history:
            return "（无历史对话）"

        formatted = []
        for i, (human, ai) in enumerate(chat_history[-6:], start=1):
            formatted.append(f"Q{i}: {human}")
            formatted.append(f"A{i}: {ai[:100]}..." if len(ai) > 100 else f"A{i}: {ai}")

        return "\n".join(formatted)
