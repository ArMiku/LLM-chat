"""Pagination utilities."""

from typing import Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class PaginationParams(BaseModel):
    """Pagination parameters."""

    page: int = 1
    page_size: int = 20

    def get_offset(self) -> int:
        """
        Calculate offset for database query.

        Returns:
            int: Offset value
        """
        return (self.page - 1) * self.page_size

    def get_limit(self) -> int:
        """
        Get limit for database query.

        Returns:
            int: Limit value
        """
        return self.page_size


class PaginatedResponse(BaseModel, Generic[T]):
    """Paginated response model."""

    page: int
    page_size: int
    total: int
    has_more: bool
    data: list[T]

    @classmethod
    def create(cls, data: list[T], total: int, page: int, page_size: int) -> "PaginatedResponse[T]":
        """
        Create a paginated response.

        Args:
            data: List of items
            total: Total number of items
            page: Current page number
            page_size: Items per page

        Returns:
            PaginatedResponse: Paginated response
        """
        total_pages = (total + page_size - 1) // page_size
        has_more = page < total_pages

        return cls(page=page, page_size=page_size, total=total, has_more=has_more, data=data)
