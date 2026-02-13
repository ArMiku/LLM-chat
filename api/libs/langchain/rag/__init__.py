"""RAG (Retrieval-Augmented Generation) components for knowledge base chat.

This package contains components for:
- DifyRetrievalService: Service for interacting with Dify knowledge base API
- DifyRetriever: LangChain-compatible retriever for Dify knowledge bases
- QueryRewriter: Query rewriting components for improved retrieval
- PromptTemplateManager: Template management for RAG prompts
- RetrievalPostProcessor: Post-processing of retrieval results
- EnhancedRAGChain: Complete RAG flow orchestration
"""

from .dify_retriever import DifyRetriever
from .dify_service import (
    DifyRetrievalConfig,
    DifyRetrievalService,
    RerankingMode,
    RetrievalModelConfig,
    RetrievalResult,
    SearchMethod,
)
from .postprocessor import ProcessedRetrievalResult, RetrievalPostProcessor
from .prompt_templates import (
    PromptContext,
    PromptStrategy,
    PromptTemplateManager,
)
from .query_rewriter import (
    KeywordBasedQueryRewriter,
    LLMBasedQueryRewriter,
    QueryRewriter,
)
from .rag_chain import EnhancedRAGChain, RAGConfig, RAGResult

__all__ = [
    # Dify Service
    "DifyRetrievalService",
    "DifyRetrievalConfig",
    "RetrievalModelConfig",
    "RetrievalResult",
    "SearchMethod",
    "RerankingMode",
    # Retriever
    "DifyRetriever",
    # Query Rewriter
    "QueryRewriter",
    "LLMBasedQueryRewriter",
    "KeywordBasedQueryRewriter",
    # Prompt Templates
    "PromptTemplateManager",
    "PromptStrategy",
    "PromptContext",
    # PostProcessor
    "RetrievalPostProcessor",
    "ProcessedRetrievalResult",
    # RAG Chain
    "EnhancedRAGChain",
    "RAGConfig",
    "RAGResult",
]
