"""Configuration loader with singleton pattern."""

from functools import lru_cache

from configs.settings import Settings


@lru_cache()
def get_settings() -> Settings:
    """
    Get application settings singleton.

    Returns:
        Settings: Application settings instance
    """
    return Settings()
