"""Langfuse tracing integration module.

This module provides Langfuse client initialization and tracing utilities
for the knowledge chat API. It enables detailed observability of the RAG
workflow including query rewriting, retrieval, and LLM generation.

Usage:
    from libs.langfuse import get_langfuse_client, langfuse_handler

    # Get the Langfuse client for manual tracing
    langfuse = get_langfuse_client()

    # Get the LangChain callback handler
    handler = langfuse_handler()
"""

import logging
from contextlib import nullcontext
from typing import ContextManager

from configs.config import get_settings
from langfuse import Langfuse
from langfuse.langchain import CallbackHandler

try:
    from langchain_core.callbacks import (
        BaseCallbackHandler as LangchainBaseCallbackHandler,
    )
except ImportError:
    from langchain.callbacks.base import (  # type: ignore
        BaseCallbackHandler as LangchainBaseCallbackHandler,
    )

settings = get_settings()

logger = logging.getLogger(__name__)

# Global Langfuse client instance
_langfuse_client: Langfuse | None = None
_langfuse_handler: CallbackHandler | None = None


class _SafeCallbackProxy(LangchainBaseCallbackHandler):
    def __init__(self, handler: LangchainBaseCallbackHandler) -> None:
        self._handler = handler
        self.run_inline = getattr(handler, "run_inline", True)

    def __getattribute__(self, name: str) -> object:
        if name in {"_handler", "run_inline", "__class__", "__dict__"}:
            return object.__getattribute__(self, name)

        handler = object.__getattribute__(self, "_handler")
        if hasattr(handler, name):
            attr = getattr(handler, name)
            if callable(attr):
                def _safe(*args: object, **kwargs: object) -> object:
                    try:
                        return attr(*args, **kwargs)
                    except Exception as e:
                        logger.warning(f"Langfuse callback failed in {name}: {e}")
                        return None

                return _safe
            return attr

        return object.__getattribute__(self, name)


def get_langfuse_client() -> Langfuse | None:
    """Get or create the Langfuse client instance.

    Returns:
        Langfuse client instance or None if not enabled
    """
    global _langfuse_client

    if not settings.LANGFUSE_ENABLED:
        logger.debug("Langfuse is disabled, skipping client initialization")
        return None

    if _langfuse_client is None:
        try:
            _langfuse_client = Langfuse(
                public_key=settings.LANGFUSE_PUBLIC_KEY,
                secret_key=settings.LANGFUSE_SECRET_KEY,
                host=settings.LANGFUSE_HOST,
            )
            logger.info(
                f"Langfuse client initialized: host={settings.LANGFUSE_HOST}"
            )
        except Exception as e:
            logger.error(f"Failed to initialize Langfuse client: {e}")
            return None

    return _langfuse_client


def safe_start_as_current_span(
    client: Langfuse | None,
    **kwargs: object,
) -> ContextManager[object]:
    if not client:
        return nullcontext()
    try:
        return client.start_as_current_span(**kwargs)
    except Exception as e:
        logger.warning(f"Failed to start Langfuse span: {e}")
        return nullcontext()


def safe_start_as_current_generation(
    client: Langfuse | None,
    **kwargs: object,
) -> ContextManager[object]:
    if not client:
        return nullcontext()
    try:
        return client.start_as_current_generation(**kwargs)
    except Exception as e:
        logger.warning(f"Failed to start Langfuse generation: {e}")
        return nullcontext()


def safe_update_span(span: object | None, **kwargs: object) -> None:
    if not span:
        return
    try:
        span.update(**kwargs)
    except Exception as e:
        logger.warning(f"Failed to update Langfuse span: {e}")


def safe_update_trace(span: object | None, **kwargs: object) -> None:
    if not span:
        return
    try:
        span.update_trace(**kwargs)
    except Exception as e:
        logger.warning(f"Failed to update Langfuse trace: {e}")


def langfuse_handler() -> CallbackHandler | None:
    """Get or create the LangChain callback handler.

    Returns:
        Langfuse CallbackHandler for LangChain integration, or None if not enabled
    """
    global _langfuse_handler

    if not settings.LANGFUSE_ENABLED:
        return None

    if _langfuse_handler is None:
        langfuse = get_langfuse_client()
        if langfuse:
            try:
                _langfuse_handler = CallbackHandler(
                    public_key=settings.LANGFUSE_PUBLIC_KEY,
                    update_trace=False,
                )
            except TypeError:
                try:
                    _langfuse_handler = CallbackHandler()
                except Exception as e:
                    logger.error(f"Failed to create Langfuse handler: {e}")
                    return None
            except Exception as e:
                logger.error(f"Failed to create Langfuse handler: {e}")
                return None

    return _langfuse_handler


def safe_langfuse_handler() -> LangchainBaseCallbackHandler | None:
    handler = langfuse_handler()
    if not handler:
        return None
    return _SafeCallbackProxy(handler)


def get_tracing_context(
    conversation_id: str,
    user_id: str,
    query: str,
) -> dict[str, str | None]:
    """Create tracing context for a chat request.

    Args:
        conversation_id: Conversation identifier
        user_id: User identifier
        query: User query

    Returns:
        Dictionary with trace_id and session_id for context propagation
    """
    if not settings.LANGFUSE_ENABLED:
        return {"trace_id": None, "session_id": None}

    langfuse = get_langfuse_client()
    if not langfuse:
        return {"trace_id": None, "session_id": None}

    return {
        "trace_id": langfuse.get_current_trace_id(),
        "session_id": conversation_id,
    }


def flush_langfuse() -> None:
    """Flush pending Langfuse events.

    Call this in shutdown handlers or after streaming responses
    to ensure all events are sent to Langfuse.
    """
    global _langfuse_client

    if _langfuse_client:
        try:
            _langfuse_client.flush()
        except Exception as e:
            logger.warning(f"Failed to flush Langfuse events: {e}")


def safe_flush(langfuse: Langfuse | None) -> None:
    if not langfuse:
        return
    try:
        langfuse.flush()
    except Exception as e:
        logger.warning(f"Failed to flush Langfuse events: {e}")


def shutdown_langfuse() -> None:
    """Shutdown the Langfuse client gracefully.

    Call this during application shutdown to ensure all events are sent.
    """
    global _langfuse_client, _langfuse_handler

    if _langfuse_client:
        try:
            _langfuse_client.flush()
            _langfuse_client.shutdown()
        except Exception as e:
            logger.warning(f"Error shutting down Langfuse: {e}")
        finally:
            _langfuse_client = None
            _langfuse_handler = None
