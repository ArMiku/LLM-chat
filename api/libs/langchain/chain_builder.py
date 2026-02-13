"""LangChain chain builder for RAG conversations."""

from typing import Any

from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables import RunnablePassthrough

from libs.langchain.retriever import DifyRetriever
from libs.llm.factory import LLMFactory


class ChainBuilder:
    """Builder for LangChain conversation chains."""

    def __init__(self, llm_factory: LLMFactory) -> None:
        """
        Initialize chain builder.

        Args:
            llm_factory: LLM factory for creating models
        """
        self.llm_factory = llm_factory

    def build_rag_chain(
        self,
        retriever: DifyRetriever,
        model: str,
        enable_reasoning: bool = False,
        enable_search: bool = False,
        conversation_id: str | None = None,
    ) -> Any:
        """
        Build a RAG conversation chain.

        NOTE: Retriever currently returns empty results, so this acts as a basic chat.
        Future enhancements will enable full RAG capabilities.

        Args:
            retriever: Dify retriever (currently returns empty)
            model: Model name
            enable_reasoning: Enable deep thinking mode
            enable_search: Enable web search
            conversation_id: Conversation ID for tracking

        Returns:
            Runnable chain for RAG conversations
        """
        llm = self.llm_factory.create_llm(model=model, streaming=True, temperature=0.7)

        prompt = self._build_prompt(enable_reasoning, enable_search)

        def format_docs(docs: list[Any]) -> str:
            return "\n\n".join(doc.page_content for doc in docs)

        def format_chat_history(chat_history: list[tuple[str, str]]) -> list[Any]:
            messages = []
            for human, ai in chat_history:
                messages.append(HumanMessage(content=human))
                messages.append(AIMessage(content=ai))
            return messages

        chain = (
            {
                "context": retriever | format_docs,
                "question": RunnablePassthrough(),
                "chat_history": lambda x: format_chat_history(x.get("chat_history", [])),
            }
            | prompt
            | llm
        )

        return chain

    def _build_prompt(self, enable_reasoning: bool, enable_search: bool) -> ChatPromptTemplate:
        """
        Build prompt template based on configuration.

        Args:
            enable_reasoning: Enable reasoning mode
            enable_search: Enable search mode

        Returns:
            ChatPromptTemplate: Configured prompt template
        """
        if enable_reasoning:
            system_message = """You are a helpful assistant with deep thinking capabilities.
Think step by step and provide detailed reasoning for your answer.

Use the following pieces of context to answer the question.
If you don't know the answer, just say that you don't know, don't try to make up an answer.

Context: {context}"""
        else:
            system_message = """Use the following pieces of context to answer the question at the end.
If you don't know the answer, just say that you don't know, don't try to make up an answer.

Context: {context}"""

        return ChatPromptTemplate.from_messages(
            [
                ("system", system_message),
                MessagesPlaceholder(variable_name="chat_history"),
                ("human", "{question}"),
            ]
        )
