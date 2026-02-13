"""Dify API client for knowledge base retrieval."""

import httpx


class DifyClient:
    """Dify API client for knowledge base operations."""

    def __init__(self, api_base: str, api_key: str) -> None:
        """
        Initialize Dify client.

        Args:
            api_base: Dify API base URL
            api_key: Dify API key
        """
        self.api_base = api_base
        self.api_key = api_key
        self.client = httpx.AsyncClient(
            base_url=api_base, headers={"Authorization": f"Bearer {api_key}"}, timeout=30.0
        )

    async def retrieve(self, query: str, dataset_ids: list[str], top_k: int = 5) -> list[dict[str, str]]:
        """
        Retrieve documents from Dify knowledge base.

        NOTE: This is a stub implementation that returns empty results.
        TODO: Implement actual Dify retrieval logic in future iterations.

        Args:
            query: Search query
            dataset_ids: List of dataset IDs to search
            top_k: Number of results to return

        Returns:
            list[dict]: List of retrieved documents (currently empty)
        """
        # TODO: Implement actual Dify API call
        # response = await self.client.post(
        #     "/v1/datasets/retrieve",
        #     json={
        #         "query": query,
        #         "dataset_ids": dataset_ids,
        #         "top_k": top_k
        #     }
        # )
        # response.raise_for_status()
        # return response.json()["data"]

        # Return empty results for now
        return []

    async def list_datasets(
        self,
        page: int = 1,
        limit: int = 100,
        keyword: str | None = None,
    ) -> dict:
        """
        List datasets from Dify.

        Args:
            page: Page number
            limit: Items per page
            keyword: Search keyword

        Returns:
            dict: Response with data, has_more, limit, total, page
        """
        params = {"page": page, "limit": limit}
        if keyword:
            params["keyword"] = keyword

        response = await self.client.get("/datasets", params=params)
        response.raise_for_status()
        return response.json()

    async def close(self) -> None:
        """Close the HTTP client."""
        await self.client.aclose()
