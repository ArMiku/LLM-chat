"""Redis extension for caching and session management."""

from typing import Any

import redis

from configs.config import get_settings

settings = get_settings()

# Create Redis client
redis_client = redis.from_url(
    settings.REDIS_URL,
    decode_responses=True,
    socket_connect_timeout=5,
    socket_timeout=5,
)


def get_redis() -> redis.Redis:
    """
    Get Redis client for dependency injection.

    Returns:
        Redis: Redis client instance
    """
    return redis_client


def is_token_blacklisted(token: str) -> bool:
    """
    Check if a token is blacklisted.

    Args:
        token: JWT token to check

    Returns:
        bool: True if token is blacklisted, False otherwise
    """
    return redis_client.exists(f"blacklist:{token}") > 0


def blacklist_token(token: str, expire_seconds: int) -> None:
    """
    Add a token to the blacklist.

    Args:
        token: JWT token to blacklist
        expire_seconds: Expiration time in seconds
    """
    redis_client.setex(f"blacklist:{token}", expire_seconds, "1")
