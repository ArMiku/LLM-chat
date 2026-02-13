"""Retrieval result post-processing components.

This module provides utilities for processing retrieval results including
deduplication, quality filtering, merging, and scoring.
"""

from dataclasses import dataclass

from langchain_core.documents import Document


@dataclass
class ProcessedRetrievalResult:
    """Processed retrieval result container.

    Attributes:
        content: Combined and processed content string.
        sources: List of unique source identifiers.
        combined_score: Combined relevance score.
        chunks_count: Number of original chunks processed.
    """
    content: str
    sources: list[str]
    combined_score: float
    chunks_count: int


class RetrievalPostProcessor:
    """Post-processor for retrieval results.

    Provides functionality for:
    - Deduplicating similar documents
    - Filtering low-quality results
    - Sorting by relevance
    - Merging content chunks
    - Calculating combined scores

    Attributes:
        dedup_strategy: Deduplication strategy to use.
        merge_strategy: Content merging strategy.
        max_content_length: Maximum length of combined content.
        score_weights: Weights for score calculation.

    Example:
        >>> processor = RetrievalPostProcessor(
        ...     dedup_strategy="content",
        ...     max_content_length=4000
        ... )
        >>> result = processor.process(
        ...     documents,
        ...     original_query="How to use the API?"
        ... )
    """

    def __init__(
        self,
        dedup_strategy: str = "content",
        merge_strategy: str = "concatenate",
        max_content_length: int = 4000,
        score_weights: dict[str, float] | None = None,
    ) -> None:
        """Initialize the post-processor.

        Args:
            dedup_strategy: Deduplication strategy ("content" or None).
            merge_strategy: Content merging strategy.
            max_content_length: Maximum combined content length.
            score_weights: Weights for score calculation.
        """
        self.dedup_strategy = dedup_strategy
        self.merge_strategy = merge_strategy
        self.max_content_length = max_content_length
        self.score_weights = score_weights or {"score": 1.0}

    def process(
        self,
        documents: list[Document],
        original_query: str,
    ) -> ProcessedRetrievalResult:
        """Process retrieval results.

        Args:
            documents: List of retrieved documents.
            original_query: The original user query.

        Returns:
            ProcessedRetrievalResult with merged content and metadata.
        """
        # 1. Deduplicate
        deduped = self._deduplicate(documents)

        # 2. Filter low-quality results
        filtered = self._filter_quality(deduped)

        # 3. Sort by relevance
        sorted_docs = self._sort_by_relevance(filtered, original_query)

        # 4. Merge content chunks
        combined = self._merge_content(sorted_docs)

        # 5. Collect unique sources
        sources = list(set(
            doc.metadata.get("document_name", "")
            or doc.metadata.get("source", "")
            for doc in sorted_docs
        ))

        # 6. Calculate combined score
        combined_score = self._calculate_combined_score(sorted_docs)

        return ProcessedRetrievalResult(
            content=combined,
            sources=sources,
            combined_score=combined_score,
            chunks_count=len(sorted_docs),
        )

    def _deduplicate(self, documents: list[Document]) -> list[Document]:
        """Remove duplicate documents.

        Args:
            documents: List of documents.

        Returns:
            Deduplicated list of documents.
        """
        if self.dedup_strategy == "content":
            seen_contents: set[int] = set()
            unique_docs = []

            for doc in documents:
                # Use content hash for deduplication
                content_hash = hash(doc.page_content[:100])
                if content_hash not in seen_contents:
                    seen_contents.add(content_hash)
                    unique_docs.append(doc)

            return unique_docs

        return documents

    def _filter_quality(self, documents: list[Document]) -> list[Document]:
        """Filter out low-quality results.

        Args:
            documents: List of documents.

        Returns:
            Filtered list of documents.
        """
        min_length = 10
        filtered = [
            doc for doc in documents
            if len(doc.page_content.strip()) >= min_length
        ]
        return filtered

    def _sort_by_relevance(
        self,
        documents: list[Document],
        query: str,
    ) -> list[Document]:
        """Sort documents by relevance score.

        Args:
            documents: List of documents.
            query: The original query (for potential future use).

        Returns:
            Sorted list of documents.
        """
        # Sort by score in descending order
        sorted_docs = sorted(
            documents,
            key=lambda doc: doc.metadata.get("score", 0.0),
            reverse=True,
        )
        return sorted_docs

    def _merge_content(self, documents: list[Document]) -> str:
        """Merge document content into a single string.

        Args:
            documents: List of documents.

        Returns:
            Combined content string.
        """
        if not documents:
            return ""

        if self.merge_strategy == "concatenate":
            contents = [doc.page_content for doc in documents]
            combined = "\n\n".join(contents)
        else:
            # Simple concatenation
            combined = "\n\n".join(doc.page_content for doc in documents)

        # Truncate if exceeds max length
        if len(combined) > self.max_content_length:
            combined = combined[: self.max_content_length] + "..."

        return combined

    def _calculate_combined_score(self, documents: list[Document]) -> float:
        """Calculate combined relevance score.

        Args:
            documents: List of documents.

        Returns:
            Combined score as a float.
        """
        if not documents:
            return 0.0

        weights = self.score_weights
        total_score = 0.0

        for doc in documents:
            doc_score = doc.metadata.get("score", 0.0)
            # Use weighted average with position boost
            position_weight = 1.0 / (documents.index(doc) + 1)
            total_score += doc_score * position_weight * weights.get("score", 1.0)

        return total_score
