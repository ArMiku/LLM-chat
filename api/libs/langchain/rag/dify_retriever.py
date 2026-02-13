"""LangChain-compatible retriever for Dify knowledge bases.

This module provides the DifyRetriever class that integrates with LangChain's
retriever interface for seamless use in RAG chains.
"""

import asyncio
import logging
from typing import Any

from langchain_core.callbacks.manager import (
    AsyncCallbackManagerForRetrieverRun,
    CallbackManagerForRetrieverRun,
)
from langchain_core.documents import Document
from langchain_core.retrievers import BaseRetriever

from .dify_service import (
    DifyRetrievalService,
    RetrievalModelConfig,
    SearchMethod,
)

logger = logging.getLogger(__name__)


class DifyRetriever(BaseRetriever):
    """LangChain retriever for Dify knowledge bases.

    This retriever integrates with LangChain's retriever interface,
    supporting retrieval from multiple Dify knowledge bases with
    configurable search methods.

    Attributes:
        dify_service: The Dify retrieval service instance.
        dataset_ids: List of knowledge base IDs to search.
        search_method: Search method to use.
        top_k: Total number of results to return.
        top_k_per_dataset: Results to retrieve per knowledge base.
        score_threshold: Minimum score threshold for results.
        weights: Weight for semantic search in hybrid mode.
        reranking_enable: Whether to enable reranking.

    Example:
        >>> service = DifyRetrievalService(config)
        >>> retriever = DifyRetriever(
        ...     dify_service=service,
        ...     dataset_ids=["ds-1", "ds-2"],
        ...     search_method=SearchMethod.HYBRID_SEARCH,
        ...     top_k=5
        ... )
        >>> docs = retriever.invoke("How to use the API?")
    """

    dify_service: DifyRetrievalService
    dataset_ids: list[str]
    search_method: SearchMethod = SearchMethod.HYBRID_SEARCH
    top_k: int = 5
    top_k_per_dataset: int = 3
    score_threshold: float | None = None
    weights: float | None = None
    reranking_enable: bool = False

    class Config:
        """Pydantic model configuration."""
        arbitrary_types_allowed = True

    def _get_relevant_documents(
        self,
        query: str,
        run_manager: CallbackManagerForRetrieverRun | None = None,
    ) -> list[Document]:
        """Synchronously retrieve relevant documents.

        Args:
            query: The search query.
            run_manager: Optional callback manager for the run.

        Returns:
            List of relevant documents sorted by relevance.
        """
        return asyncio.run(
            self._aget_relevant_documents(query, run_manager)
        )

    async def _aget_relevant_documents(
        self,
        query: str,
        run_manager: AsyncCallbackManagerForRetrieverRun | None = None,
    ) -> list[Document]:
        """Asynchronously retrieve relevant documents.

        Args:
            query: The search query.
            run_manager: Optional async callback manager for the run.

        Returns:
            List of relevant documents sorted by relevance.

        Raises:
            Exception: If retrieval fails.
        """
        try:
            # Build retrieval configuration
            retrieval_model = RetrievalModelConfig(
                search_method=self.search_method,
                reranking_enable=self.reranking_enable,
                top_k=self.top_k_per_dataset,
                score_threshold_enabled=self.score_threshold is not None,
                score_threshold=self.score_threshold,
                weights=self.weights,
            )

            # Retrieve from multiple knowledge bases
            results = await self.dify_service.retrieve_multiple(
                query=query,
                dataset_ids=self.dataset_ids,
                retrieval_model=retrieval_model,
                top_k_per_dataset=self.top_k_per_dataset,
                aggregate_top_k=self.top_k,
            )

            # Convert to LangChain Documents
            documents = []
            for result in results:
                doc = Document(
                    page_content=result.content,
                    metadata={
                        "segment_id": result.segment_id,
                        "document_id": result.document_id,
                        "document_name": result.document_name,
                        "data_source_type": result.data_source_type,
                        "score": result.score,
                        "word_count": result.word_count,
                        "keywords": result.keywords,
                        **(result.metadata or {}),
                    },
                )
                documents.append(doc)

            logger.debug(
                f"DifyRetriever._aget_relevant_documents: "
                f"query='{query[:50]}...', "
                f"datasets={len(self.dataset_ids)}, "
                f"results={len(documents)}"
            )

            # Callback notification
            if run_manager:
                await run_manager.on_retriever_end(documents)

            return documents

        except Exception as e:
            logger.exception("Dify retrieval failed")
            if run_manager:
                await run_manager.on_retriever_error(e)
            raise

    def invoke(
        self,
        input: str | dict[str, Any],
        config: dict[str, Any] | None = None,
    ) -> list[Document]:
        """Invoke the retriever with the given input.

        Implements LangChain's Runnable interface.

        Args:
            input: The input, either a query string or a dict with 'query' key.
            config: Optional configuration dictionary.

        Returns:
            List of retrieved documents.
        """
        if isinstance(input, dict):
            query = input.get("query", "")
        else:
            query = input

        return self._get_relevant_documents(query)

    async def ainvoke(
        self,
        input: str | dict[str, Any],
        config: dict[str, Any] | None = None,
    ) -> list[Document]:
        """Asynchronously invoke the retriever.

        Implements LangChain's Runnable interface.

        Args:
            input: The input, either a query string or a dict with 'query' key.
            config: Optional configuration dictionary.

        Returns:
            List of retrieved documents.
        """
        if isinstance(input, dict):
            query = input.get("query", "")
        else:
            query = input

        return await self._aget_relevant_documents(query)
