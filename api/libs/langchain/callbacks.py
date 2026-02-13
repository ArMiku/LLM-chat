"""Langfuse callback handler for LangChain tracing."""

from langchain.callbacks.base import BaseCallbackHandler


class LangfuseCallbackHandler(BaseCallbackHandler):
    """
    Langfuse callback handler for tracing LangChain operations.

    NOTE: This is a stub implementation.
    TODO: Implement actual Langfuse integration when needed.
    """

    def __init__(self, trace_name: str, metadata: dict[str, str]) -> None:
        """
        Initialize Langfuse callback handler.

        Args:
            trace_name: Name for the trace
            metadata: Metadata for the trace
        """
        self.trace_name = trace_name
        self.metadata = metadata
        self.trace = None

    def on_chain_start(self, serialized: dict[str, str], inputs: dict[str, str], **kwargs: dict[str, str]) -> None:
        """
        Called when chain starts.

        Args:
            serialized: Serialized chain
            inputs: Input data
            **kwargs: Additional arguments
        """
        # TODO: Create Langfuse trace
        pass

    def on_llm_start(self, serialized: dict[str, str], prompts: list[str], **kwargs: dict[str, str]) -> None:
        """
        Called when LLM starts.

        Args:
            serialized: Serialized LLM
            prompts: Input prompts
            **kwargs: Additional arguments
        """
        # TODO: Log LLM call start
        pass

    def on_llm_end(self, response: dict[str, str], **kwargs: dict[str, str]) -> None:
        """
        Called when LLM ends.

        Args:
            response: LLM response
            **kwargs: Additional arguments
        """
        # TODO: Log LLM call end with token usage
        pass

    def on_chain_end(self, outputs: dict[str, str], **kwargs: dict[str, str]) -> None:
        """
        Called when chain ends.

        Args:
            outputs: Output data
            **kwargs: Additional arguments
        """
        # TODO: Update trace with outputs
        pass
