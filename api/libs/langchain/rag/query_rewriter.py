"""Query rewriting components for improved retrieval.

This module provides classes for rewriting user queries to improve
retrieval quality, especially in multi-turn conversation scenarios.
"""

import re
from abc import ABC, abstractmethod
from typing import Any

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import Runnable


class QueryRewriter(ABC):
    """Abstract base class for query rewriting strategies.

    Implementations should provide the rewrite method to transform
    user queries into retrieval-optimized queries.
    """

    @abstractmethod
    async def rewrite(
        self,
        query: str,
        chat_history: list[tuple[str, str]] | None = None,
        context: dict[str, Any] | None = None,
    ) -> str:
        """Rewrite a user query.

        Args:
            query: The original user query.
            chat_history: Conversation history as [(human, ai), ...].
            context: Additional context information.

        Returns:
            The rewritten query optimized for retrieval.
        """
        pass


class LLMBasedQueryRewriter(QueryRewriter):
    """LLM-based intelligent query rewriter.

    Uses a language model to understand conversation context and
    rewrite queries for better retrieval results.

    Attributes:
        llm: The language model to use for rewriting.
        max_history_turns: Maximum number of conversation turns to consider.
        rewrite_prompt: Custom prompt template for rewriting.
    """

    def __init__(
        self,
        llm: Runnable,
        max_history_turns: int = 3,
        rewrite_prompt: str | None = None,
    ) -> None:
        """Initialize the LLM-based query rewriter.

        Args:
            llm: Language model for query rewriting.
            max_history_turns: Maximum conversation turns to include.
            rewrite_prompt: Optional custom prompt template.
        """
        self.llm = llm
        self.max_history_turns = max_history_turns

        # Default rewrite prompt
        self.rewrite_prompt = rewrite_prompt or """你是一个专业的查询改写和翻译助手，专门帮助用户优化搜索查询。

## 重要说明
知识库中存储的所有文档都是英文，因此检索查询必须是英文才能获得最佳匹配效果。

## 任务说明
1. 将用户的问题改写成一个独立、完整、适合知识库检索的查询语句
2. 如果用户问题是非英文（如中文），改写后必须翻译成英文
3. 如果用户问题已是英文，改写后保持英文

## 改写原则
1. **独立完整性**：确保改写后的问题不依赖对话上下文也能被理解
2. **关键词提取**：保留问题中的核心实体、概念和专有名词
3. **语义扩展**：适当补充同义词或相关术语（如果有助于检索）
4. **冗余消除**：删除不影响语义的口语化表达和冗余信息
5. **长度控制**：改写后的查询应简洁明了，通常不超过原问题长度的 150%
6. **语言一致性**：最终输出必须是英文，以确保与英文向量数据库的最佳语义匹配

## 对话历史
{chat_history}

## 用户当前问题
{query}

## 改写要求
- 如果当前问题是完整的且不依赖历史，直接使用或微调
- 如果引用了历史内容（如"它"、"这个"、"上文"），需要明确指出具体指代
- 保持问题的专业性和准确性
- 必须检测用户问题的语言，如非英文则翻译成英文
- 输出格式：仅输出改写且翻译后的英文查询语句，不要添加任何解释或语言标记

## 改写后的英文查询："""

        self.prompt_template = ChatPromptTemplate.from_messages([
            ("human", self.rewrite_prompt),
        ])

    async def rewrite(
        self,
        query: str,
        chat_history: list[tuple[str, str]] | None = None,
        context: dict[str, Any] | None = None,
    ) -> str:
        """Rewrite the query using the LLM.

        Args:
            query: The original user query.
            chat_history: Conversation history.
            context: Additional context.

        Returns:
            The rewritten query.
        """
        # Format conversation history
        formatted_history = self._format_chat_history(chat_history)

        # Build input
        input_values = {
            "query": query,
            "chat_history": formatted_history or "(No conversation history)",
        }

        # Invoke LLM for rewriting
        response = await (self.prompt_template | self.llm).ainvoke(input_values)
        rewritten_query = getattr(response, "content", "")
        if not rewritten_query:
            rewritten_query = str(response)
        rewritten_query = rewritten_query.strip()

        return rewritten_query

    def _format_chat_history(
        self,
        chat_history: list[tuple[str, str]] | None,
    ) -> str:
        """Format conversation history as text.

        Args:
            chat_history: Conversation history.

        Returns:
            Formatted history string.
        """
        if not chat_history:
            return ""

        # Only keep the most recent N turns
        recent_history = chat_history[-self.max_history_turns * 2:]

        formatted = []
        for i, (human, ai) in enumerate(recent_history):
            formatted.append(f"Q: {human}")
            formatted.append(f"A: {ai[:200]}..." if len(ai) > 200 else f"A: {ai}")

        return "\n".join(formatted)


class KeywordBasedQueryRewriter(QueryRewriter):
    """Lightweight keyword-based query rewriter.

    Uses rule-based methods to extract keywords and resolve pronouns
    without requiring an LLM. Suitable for low-latency scenarios.

    Attributes:
        entity_extractor: Optional function for entity extraction.
    """

    # Common pronoun mappings
    PRONOUN_MAPPING: dict[str, str] = {
        "它": "",
        "这个": "",
        "那个": "",
        "这些": "",
        "那些": "",
        "其": "",
    }

    # Stop words to remove
    STOP_WORDS: frozenset[str] = frozenset({
        "请问", "我想问一下", "麻烦你", "能不能", "是否",
        "怎么样", "多少钱", "为什么", "怎么", "怎样",
    })

    def __init__(
        self,
        entity_extractor: Any | None = None,
    ) -> None:
        """Initialize the keyword-based query rewriter.

        Args:
            entity_extractor: Optional entity extraction function.
        """
        self.entity_extractor = entity_extractor

    async def rewrite(
        self,
        query: str,
        chat_history: list[tuple[str, str]] | None = None,
        context: dict[str, Any] | None = None,
    ) -> str:
        """Rewrite the query using rule-based methods.

        Args:
            query: The original user query.
            chat_history: Conversation history.
            context: Additional context.

        Returns:
            The rewritten query.
        """
        # 1. Remove stop words and colloquial expressions
        cleaned_query = self._clean_query(query)

        # 2. Resolve pronoun references
        resolved_query = self._resolve_pronouns(cleaned_query, chat_history)

        # 3. Extract keywords
        keywords = self._extract_keywords(resolved_query)

        # 4. Build retrieval query
        retrieval_query = self._build_retrieval_query(keywords)

        return retrieval_query

    def _clean_query(self, query: str) -> str:
        """Clean the query by removing redundant expressions.

        Args:
            query: The original query.

        Returns:
            Cleaned query.
        """
        result = query.strip()

        # Remove stop word prefixes
        for stop_word in self.STOP_WORDS:
            if result.startswith(stop_word):
                result = result[len(stop_word):].strip()

        # Remove common colloquial suffixes
        suffixes = ["？", "?", "吗", "呢", "吧"]
        for suffix in suffixes:
            if result.endswith(suffix):
                result = result[:-1].strip()

        return result

    def _resolve_pronouns(
        self,
        query: str,
        chat_history: list[tuple[str, str]] | None,
    ) -> str:
        """Resolve pronoun references using conversation history.

        Args:
            query: The query with potential pronouns.
            chat_history: Conversation history.

        Returns:
            Query with pronouns resolved.
        """
        if not chat_history or not query:
            return query

        # Check if query contains pronouns
        has_pronoun = any(
            word in query for word in self.PRONOUN_MAPPING.keys()
        )

        if not has_pronoun:
            return query

        # Get the most recent human question as reference
        last_human_question = None
        for human, ai in reversed(chat_history):
            if human:
                last_human_question = human
                break

        if not last_human_question:
            return query

        # Simple replacement strategy
        resolved = query
        for pronoun in self.PRONOUN_MAPPING.keys():
            if pronoun in query:
                resolved = resolved.replace(
                    pronoun,
                    f"关于{last_human_question[:30]}...",
                    1,
                )

        return resolved

    def _extract_keywords(self, query: str) -> list[str]:
        """Extract keywords from the query.

        Args:
            query: The query string.

        Returns:
            List of extracted keywords.
        """
        # Remove punctuation
        cleaned = re.sub(r"[，。！？、；：]", " ", query)

        # Simple word split (in production, use jieba or similar)
        words = cleaned.split()

        # Filter stop words and short words
        keywords = [
            w for w in words
            if len(w) >= 2 and w not in self.STOP_WORDS
        ]

        return keywords

    def _build_retrieval_query(self, keywords: list[str]) -> str:
        """Build the retrieval query from keywords.

        Args:
            keywords: List of keywords.

        Returns:
            Combined retrieval query string.
        """
        if not keywords:
            return ""

        # Join with spaces (suitable for most retrieval systems)
        return " ".join(keywords)
