"""Dify knowledge base retrieval service.

This module provides the DifyRetrievalService class for interacting with
Dify's knowledge base API to perform semantic retrieval.
"""

import asyncio
import logging
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

import httpx

logger = logging.getLogger(__name__)


class SearchMethod(StrEnum):
    """Retrieval search method enumeration.

    Attributes:
        HYBRID_SEARCH: Hybrid search combining semantic and keyword search.
        SEMANTIC_SEARCH: Semantic search using embeddings.
        FULL_TEXT_SEARCH: Full-text search on document content.
        KEYWORD_SEARCH: Keyword-based search.
    """
    HYBRID_SEARCH = "hybrid_search"
    SEMANTIC_SEARCH = "semantic_search"
    FULL_TEXT_SEARCH = "full_text_search"
    KEYWORD_SEARCH = "keyword_search"


class RerankingMode(StrEnum):
    """Reranking mode enumeration.

    Note: Dify handles reranking internally, so this is primarily
    for configuration purposes.
    """
    RERANKING_MODEL = "reranking_model"
    WEIGHTED_SCORE = "weighted_score"


@dataclass
class RetrievalModelConfig:
    """Configuration for the retrieval model.

    Attributes:
        search_method: The search method to use.
        reranking_enable: Whether to enable reranking (handled by Dify).
        reranking_mode: The reranking mode.
        reranking_model: Configuration for the reranking model.
        top_k: Number of top results to return.
        score_threshold_enabled: Whether to enable score threshold filtering.
        score_threshold: Minimum score threshold for results.
        weights: Weight for semantic search in hybrid mode (0-1).
    """
    search_method: SearchMethod = SearchMethod.HYBRID_SEARCH
    reranking_enable: bool = False
    reranking_mode: RerankingMode | None = None
    reranking_model: dict[str, str] | None = None
    top_k: int = 5
    score_threshold_enabled: bool = False
    score_threshold: float | None = None
    weights: float | None = None


@dataclass
class RetrievalResult:
    """Result from knowledge base retrieval.

    Attributes:
        segment_id: Unique identifier for the document segment.
        content: The text content of the retrieved segment.
        score: Relevance score from the retrieval.
        document_id: ID of the parent document.
        document_name: Name of the source document.
        data_source_type: Type of the data source.
        word_count: Number of words in the segment.
        keywords: Keywords associated with the segment.
        metadata: Additional metadata from the retrieval.
    """
    segment_id: str
    content: str
    score: float
    document_id: str
    document_name: str | None = None
    data_source_type: str | None = None
    word_count: int = 0
    keywords: list[str] = field(default_factory=list)
    metadata: dict[str, Any] | None = None


@dataclass
class DifyRetrievalConfig:
    """Configuration for Dify retrieval service.

    Attributes:
        api_base: Base URL for the Dify API.
        api_key: API key for authentication.
        timeout: Request timeout in seconds.
        max_retries: Maximum number of retry attempts.
        default_retrieval_model: Default retrieval model configuration.
    """
    api_base: str
    api_key: str
    timeout: float = 30.0
    max_retries: int = 3
    default_retrieval_model: RetrievalModelConfig | None = None


class DifyRetrievalService:
    """Service for retrieving documents from Dify knowledge bases.

    This class handles communication with Dify's knowledge base API,
    supporting retrieval from single or multiple datasets with various
    search methods and configurations.

    Example:
        >>> config = DifyRetrievalConfig(
        ...     api_base="https://api.dify.ai/v1",
        ...     api_key="your-api-key"
        ... )
        >>> service = DifyRetrievalService(config)
        >>> results = await service.retrieve(
        ...     query="How to use the API?",
        ...     dataset_id="dataset-uuid"
        ... )
    """

    def __init__(self, config: DifyRetrievalConfig) -> None:
        """Initialize the Dify retrieval service.

        Args:
            config: Configuration for the service.
        """
        self.base_url = config.api_base.rstrip("/")
        self.headers = {
            "Authorization": f"Bearer {config.api_key}",
            "Content-Type": "application/json",
        }
        self.default_retrieval_model = (
            config.default_retrieval_model or RetrievalModelConfig()
        )
        self.timeout = config.timeout
        self.max_retries = config.max_retries

    def _build_retrieval_payload(
        self,
        query: str,
        retrieval_model: RetrievalModelConfig | None = None,
    ) -> dict[str, Any]:
        """Build the request payload for retrieval.

        Args:
            query: The search query string.
            retrieval_model: Optional retrieval model configuration.

        Returns:
            Dictionary containing the request payload.
        """
        model = retrieval_model or self.default_retrieval_model

        payload: dict[str, Any] = {
            "query": query,
            "retrieval_model": {
                "search_method": model.search_method.value,
                "reranking_enable": model.reranking_enable,
                "top_k": model.top_k,
                "score_threshold_enabled": model.score_threshold_enabled,
            },
        }

        # Add optional fields
        if model.reranking_mode is not None:
            payload["retrieval_model"]["reranking_mode"] = model.reranking_mode.value

        if model.reranking_model is not None:
            payload["retrieval_model"]["reranking_model"] = model.reranking_model

        if model.score_threshold is not None:
            payload["retrieval_model"]["score_threshold"] = model.score_threshold

        if model.weights is not None:
            payload["retrieval_model"]["weights"] = model.weights

        return payload

    def _build_legacy_payload(
        self,
        query: str,
        retrieval_model: RetrievalModelConfig | None = None,
    ) -> dict[str, Any]:
        """Build legacy request payload for older Dify API versions.

        Args:
            query: The search query string.
            retrieval_model: Optional retrieval model configuration.

        Returns:
            Dictionary containing the legacy request payload.
        """
        model = retrieval_model or self.default_retrieval_model

        payload: dict[str, Any] = {
            "query": query,
            "search_method": model.search_method.value,
            "reranking_enable": model.reranking_enable,
            "top_k": model.top_k,
            "score_threshold_enabled": model.score_threshold_enabled,
        }

        if model.reranking_mode is not None:
            payload["reranking_mode"] = model.reranking_mode.value

        if model.reranking_model is not None:
            payload["reranking_model"] = model.reranking_model

        if model.score_threshold is not None:
            payload["score_threshold"] = model.score_threshold

        if model.weights is not None:
            payload["weights"] = model.weights

        return payload

    async def retrieve(
        self,
        query: str,
        dataset_id: str,
        retrieval_model: RetrievalModelConfig | None = None,
    ) -> list[RetrievalResult]:
        """Retrieve documents from a single knowledge base.

        Args:
            query: The search query string.
            dataset_id: The ID of the knowledge base to search.
            retrieval_model: Optional retrieval model configuration.

        Returns:
            List of retrieval results sorted by relevance.

        Raises:
            httpx.HTTPError: If the API request fails.
        """
        payload = self._build_retrieval_payload(query, retrieval_model)

        url = f"{self.base_url}/datasets/{dataset_id}/retrieve"

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                url,
                json=payload,
                headers=self.headers,
            )
            try:
                response.raise_for_status()
            except httpx.HTTPStatusError as exc:
                if response.status_code == 400:
                    logger.warning(
                        "Dify retrieve 400, retry with legacy payload: %s",
                        response.text,
                    )
                    legacy_payload = self._build_legacy_payload(
                        query, retrieval_model
                    )
                    response = await client.post(
                        url,
                        json=legacy_payload,
                        headers=self.headers,
                    )
                    response.raise_for_status()
                else:
                    raise exc

            data = response.json()
            results = self._parse_response(data)

        logger.info(
            f"Dify retrieve: query='{query[:50]}...', "
            f"dataset_id={dataset_id}, results={len(results)}"
        )

        return results

    async def retrieve_multiple(
        self,
        query: str,
        dataset_ids: list[str],
        retrieval_model: RetrievalModelConfig | None = None,
        top_k_per_dataset: int = 3,
        aggregate_top_k: int = 10,
    ) -> list[RetrievalResult]:
        """Retrieve from multiple knowledge bases and aggregate results.

        Args:
            query: The search query string.
            dataset_ids: List of knowledge base IDs to search.
            retrieval_model: Optional retrieval model configuration.
            top_k_per_dataset: Number of results to retrieve per dataset.
            aggregate_top_k: Total number of results after aggregation.

        Returns:
            Aggregated list of retrieval results sorted by relevance.
        """
        # Configure per-dataset retrieval with independent top_k
        per_dataset_model = None
        if retrieval_model:
            per_dataset_model = RetrievalModelConfig(
                search_method=retrieval_model.search_method,
                reranking_enable=retrieval_model.reranking_enable,
                reranking_mode=retrieval_model.reranking_mode,
                reranking_model=retrieval_model.reranking_model,
                top_k=top_k_per_dataset,
                score_threshold_enabled=retrieval_model.score_threshold_enabled,
                score_threshold=retrieval_model.score_threshold,
                weights=retrieval_model.weights,
            )

        # Parallel retrieval from all knowledge bases
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            tasks = [
                self._retrieve_single(client, query, dataset_id, per_dataset_model)
                for dataset_id in dataset_ids
            ]
            results_by_dataset = await asyncio.gather(
                *tasks, return_exceptions=True
            )

        # Merge all results
        all_results: list[RetrievalResult] = []
        for dataset_results in results_by_dataset:
            if isinstance(dataset_results, Exception):
                logger.warning(
                    f"Knowledge base retrieval failed: {dataset_results}"
                )
                continue
            all_results.extend(dataset_results)

        # Sort by score and limit to aggregate_top_k
        all_results.sort(key=lambda x: x.score, reverse=True)
        aggregated_results = all_results[:aggregate_top_k]

        logger.info(
            f"Dify retrieve_multiple: query='{query[:50]}...', "
            f"datasets={len(dataset_ids)}, "
            f"total_results={len(all_results)}, "
            f"aggregated={len(aggregated_results)}"
        )

        return aggregated_results

    async def _retrieve_single(
        self,
        client: httpx.AsyncClient,
        query: str,
        dataset_id: str,
        retrieval_model: RetrievalModelConfig | None = None,
    ) -> list[RetrievalResult]:
        """Retrieve from a single knowledge base (internal method).

        Args:
            client: HTTP client instance.
            query: The search query string.
            dataset_id: The knowledge base ID.
            retrieval_model: Retrieval model configuration.

        Returns:
            List of retrieval results.
        """
        payload = self._build_retrieval_payload(query, retrieval_model)
        url = f"{self.base_url}/datasets/{dataset_id}/retrieve"

        response = await client.post(url, json=payload, headers=self.headers)
        try:
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            if response.status_code == 400:
                logger.warning(
                    "Dify retrieve 400, retry with legacy payload: %s",
                    response.text,
                )
                legacy_payload = self._build_legacy_payload(
                    query, retrieval_model
                )
                response = await client.post(
                    url,
                    json=legacy_payload,
                    headers=self.headers,
                )
                response.raise_for_status()
            else:
                raise exc

        data = response.json()
        return self._parse_response(data)

    def _parse_response(self, data: dict[str, Any]) -> list[RetrievalResult]:
        """Parse the Dify API response into RetrievalResult objects.

        Args:
            data: The API response dictionary.

        Returns:
            List of parsed RetrievalResult objects.
        """
        results = []

        for record in data.get("records", []):
            segment = record.get("segment", {})
            document_info = segment.get("document", {})

            result = RetrievalResult(
                segment_id=segment.get("id", ""),
                content=segment.get("content", ""),
                score=record.get("score", 0.0),
                document_id=segment.get("document_id", ""),
                document_name=document_info.get("name"),
                data_source_type=document_info.get("data_source_type"),
                word_count=segment.get("word_count", 0),
                keywords=segment.get("keywords", []),
                metadata={
                    "position": segment.get("position"),
                    "index_node_id": segment.get("index_node_id"),
                },
            )
            results.append(result)

        return results
