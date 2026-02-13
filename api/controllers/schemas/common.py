"""Common response schemas."""

from typing import Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class ApiResponse(BaseModel, Generic[T]):
    """Standard API response format."""

    code: int
    message: str
    data: T | None = None

    @classmethod
    def success(cls, data: T | None = None, message: str = "Success") -> "ApiResponse[T]":
        """
        Create success response.

        Args:
            data: Response data
            message: Success message

        Returns:
            ApiResponse: Success response
        """
        return cls(code=200, message=message, data=data)

    @classmethod
    def error(cls, code: int, message: str) -> "ApiResponse[None]":
        """
        Create error response.

        Args:
            code: Error code
            message: Error message

        Returns:
            ApiResponse: Error response
        """
        return cls(code=code, message=message, data=None)
