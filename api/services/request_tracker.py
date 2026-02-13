"""Request tracker for managing streaming chat requests.

This module provides a singleton RequestTracker that tracks active
streaming requests and supports stopping them by request_id.
"""

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import AsyncGenerator

logger = logging.getLogger(__name__)


@dataclass
class ActiveRequest:
    """Represents an active streaming request.

    Attributes:
        request_id: Unique identifier for the request
        user_id: User who initiated the request
        conversation_id: Conversation ID for the request
        created_at: When the request was created
        generator: The async generator yielding stream events
        stopped: Whether the request has been stopped
    """
    request_id: str
    user_id: str
    conversation_id: str | None
    created_at: datetime = field(default_factory=datetime.now)
    generator: AsyncGenerator | None = None
    stopped: bool = False


class RequestTracker:
    """Singleton tracker for managing active streaming requests.

    This class maintains a registry of ongoing streaming requests and
    provides methods to stop them by request_id. Each request is
    associated with a user to ensure proper authorization.

    Thread Safety:
        This class uses asyncio locks for thread-safe access to the
        request registry in async contexts.

    Attributes:
        _instance: Singleton instance
        _requests: Dictionary mapping request_id to ActiveRequest
        _lock: asyncio lock for thread-safe access
    """

    _instance: "RequestTracker | None" = None
    _requests: dict[str, ActiveRequest] = {}
    _lock: asyncio.Lock = asyncio.Lock()

    def __new__(cls) -> "RequestTracker":
        """Create singleton instance."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    async def register_request(
        self,
        request_id: str,
        user_id: str,
        conversation_id: str | None,
        generator: AsyncGenerator | None = None,
    ) -> None:
        """Register a new streaming request.

        Args:
            request_id: Unique identifier for the request
            user_id: User who initiated the request
            conversation_id: Conversation ID for the request
            generator: The async generator yielding stream events
        """
        async with self._lock:
            self._requests[request_id] = ActiveRequest(
                request_id=request_id,
                user_id=user_id,
                conversation_id=conversation_id,
                generator=generator,
            )
            logger.info(f"Registered request: {request_id} for user: {user_id}")

    async def unregister_request(self, request_id: str) -> None:
        """Unregister a streaming request.

        Args:
            request_id: The request ID to unregister
        """
        async with self._lock:
            if request_id in self._requests:
                del self._requests[request_id]
                logger.info(f"Unregistered request: {request_id}")

    async def stop_request(self, request_id: str, user_id: str) -> bool:
        """Stop a streaming request by request_id.

        Args:
            request_id: The request ID to stop
            user_id: User ID for authorization

        Returns:
            True if the request was found and stopped, False otherwise
        """
        async with self._lock:
            request = self._requests.get(request_id)
            if request is None:
                logger.warning(f"Request not found: {request_id}")
                return False

            # Verify user authorization
            if request.user_id != user_id:
                logger.warning(
                    f"Unauthorized stop attempt for request: {request_id} "
                    f"by user: {user_id} (owner: {request.user_id})"
                )
                return False

            # Mark as stopped
            request.stopped = True
            logger.info(f"Stopped request: {request_id}")
            return True

    def is_stopped(self, request_id: str) -> bool:
        """Check if a request has been stopped.

        Args:
            request_id: The request ID to check

        Returns:
            True if the request exists and is stopped, False otherwise
        """
        request = self._requests.get(request_id)
        if request is None:
            return False
        return request.stopped

    async def get_request(self, request_id: str) -> ActiveRequest | None:
        """Get a request by ID.

        Args:
            request_id: The request ID to look up

        Returns:
            The ActiveRequest if found, None otherwise
        """
        async with self._lock:
            return self._requests.get(request_id)

    async def get_user_requests(self, user_id: str) -> list[ActiveRequest]:
        """Get all active requests for a user.

        Args:
            user_id: The user ID to filter by

        Returns:
            List of ActiveRequests for the user
        """
        async with self._lock:
            return [
                req for req in self._requests.values()
                if req.user_id == user_id
            ]

    async def cleanup_stale_requests(self, max_age_seconds: float = 3600) -> int:
        """Clean up stale requests older than max_age_seconds.

        Args:
            max_age_seconds: Maximum age in seconds before a request is considered stale

        Returns:
            Number of requests cleaned up
        """
        from datetime import timedelta

        cutoff = datetime.now() - timedelta(seconds=max_age_seconds)
        to_remove = []

        async with self._lock:
            for req_id, request in self._requests.items():
                if request.created_at < cutoff:
                    to_remove.append(req_id)

            for req_id in to_remove:
                del self._requests[req_id]
                logger.info(f"Cleaned up stale request: {req_id}")

        return len(to_remove)


# Global instance for import
request_tracker = RequestTracker()
