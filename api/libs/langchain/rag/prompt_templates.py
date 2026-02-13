"""Prompt template management for RAG workflows.

This module provides prompt template strategies for different RAG scenarios,
including basic, citation-based, detailed, and concise modes.
"""

from enum import StrEnum
from typing import Any

from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    SystemMessage,
)
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from pydantic import BaseModel, Field


class PromptStrategy(StrEnum):
    """Prompt strategy enumeration.

    Attributes:
        BASIC: Basic RAG prompt without special formatting.
        CITATION: Prompt with source citation requirements.
        DETAILED: Detailed response with structured sections.
        CONCISE: Concise response focused on key points.
    """
    BASIC = "basic"
    CITATION = "citation"
    DETAILED = "detailed"
    CONCISE = "concise"


class PromptContext(BaseModel):
    """Context for prompt template rendering.

    Attributes:
        retrieved_content: Content retrieved from knowledge base.
        sources: List of source identifiers.
        chat_history: Conversation history as [(human, ai), ...].
        original_query: The original user query.
        rewritten_query: The rewritten query (if applicable).
        knowledge_base_names: Names of searched knowledge bases.
        metadata: Additional metadata for the prompt.
    """
    retrieved_content: str = ""
    sources: list[str] = Field(default_factory=list)
    chat_history: list[tuple[str, str]] = Field(default_factory=list)
    original_query: str = ""
    rewritten_query: str = ""
    knowledge_base_names: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class PromptTemplateManager:
    """Manager for RAG prompt templates.

    Provides multiple prompt strategies and handles template rendering
    with conversation history and retrieval context.

    Attributes:
        default_strategy: Default prompt strategy to use.
        templates: Dictionary of prompt templates by strategy.

    Example:
        >>> manager = PromptTemplateManager()
        >>> messages = manager.format_prompt(
        ...     strategy=PromptStrategy.CITATION,
        ...     context=PromptContext(
        ...         retrieved_content="API documentation...",
        ...         sources=["doc-1"],
        ...         original_query="How to authenticate?"
        ...     )
        ... )
    """

    def __init__(
        self,
        default_strategy: PromptStrategy = PromptStrategy.CITATION,
    ) -> None:
        """Initialize the prompt template manager.

        Args:
            default_strategy: Default prompt strategy.
        """
        self.default_strategy = default_strategy
        self.templates: dict[PromptStrategy, ChatPromptTemplate] = {}

        # Initialize all strategy templates
        self._init_templates()

    def _init_templates(self) -> None:
        """Initialize templates for all strategies."""
        self.templates[PromptStrategy.BASIC] = self._build_basic_template()
        self.templates[PromptStrategy.CITATION] = self._build_citation_template()
        self.templates[PromptStrategy.DETAILED] = self._build_detailed_template()
        self.templates[PromptStrategy.CONCISE] = self._build_concise_template()

    def _build_basic_template(self) -> ChatPromptTemplate:
        """Build the basic prompt template.

        Returns:
            Basic ChatPromptTemplate.
        """
        system_message = """你是一个智能助手，请根据提供的上下文信息回答用户的问题。

## 回答要求
- 如果上下文中包含相关信息，基于这些信息回答
- 如果上下文中没有相关信息，请明确说明你不知道
- 保持回答的准确性和专业性

## 上下文信息
{retrieved_content}"""

        return ChatPromptTemplate.from_messages([
            ("system", system_message),
            MessagesPlaceholder(variable_name="chat_history"),
            ("human", "{original_query}"),
        ])

    def _build_citation_template(self) -> ChatPromptTemplate:
        """Build the citation-aware prompt template (recommended).

        Returns:
            Citation-aware ChatPromptTemplate.
        """
        system_message = """你是一个专业的知识助手，请基于提供的知识库内容回答用户的问题。

## 核心原则
- **严格基于上下文**：你的回答必须主要基于提供的知识库内容
- **诚实为本**：如果知识库中没有相关信息，明确告知用户，不要编造
- **引用来源**：在回答中标注信息来源，增强可信度

## 回答格式要求

### 当有相关信息时
使用以下格式组织回答：

1. **直接回答**：用简洁清晰的语言回答问题
2. **关键要点**：列出最重要的 2-3 个要点
3. **来源引用**：标注信息来源

示例格式：
> 基于《[文档标题]》的内容，答案是：
>
> [简要回答]
>
> 主要来源：
> - [来源1]
> - [来源2]

### 当没有相关信息时
> 对不起，我在当前知识库中没有找到与「{original_query}」相关的信息。
>
> 您可以：
> - 尝试重新表述您的问题
> - 联系管理员补充相关知识库内容
> - 换个角度提问

## 知识库来源
以下是来自知识库的检索结果：

### 检索内容
{retrieved_content}

### 来源列表
{sources_list}

## 对话历史
{chat_history_formatted}

## 用户问题
{original_query}

请基于以上信息给出准确、有依据的回答。"""

        return ChatPromptTemplate.from_messages([
            ("system", system_message),
            MessagesPlaceholder(variable_name="chat_history"),
            ("human", "{original_query}"),
        ])

    def _build_detailed_template(self) -> ChatPromptTemplate:
        """Build the detailed response prompt template.

        Returns:
            Detailed ChatPromptTemplate.
        """
        system_message = """你是一个专业的技术文档助手，请为用户提供详细、全面的回答。

## 回答结构

请按照以下结构组织您的回答：

### 1. 核心答案
用 1-2 句话直接回答问题。

### 2. 详细解释
深入解释问题的各个方面，包括：
- 背景和原理
- 关键概念说明
- 实际操作方法
- 注意事项

### 3. 相关要点
列出与问题相关的额外信息。

### 4. 参考来源
标注信息来源。

## 知识库内容
{retrieved_content}

## 对话历史
{chat_history_formatted}

## 用户问题
{original_query}"""

        return ChatPromptTemplate.from_messages([
            ("system", system_message),
            MessagesPlaceholder(variable_name="chat_history"),
            ("human", "{original_query}"),
        ])

    def _build_concise_template(self) -> ChatPromptTemplate:
        """Build the concise response prompt template.

        Returns:
            Concise ChatPromptTemplate.
        """
        system_message = """简洁回答用户问题，基于以下知识库内容。

知识库内容：
{retrieved_content}

来源：{sources_list}

历史：
{chat_history_formatted}

问题：{original_query}

请给出简洁的回答，直接切入重点。"""

        return ChatPromptTemplate.from_messages([
            ("system", system_message),
            MessagesPlaceholder(variable_name="chat_history"),
            ("human", "{original_query}"),
        ])

    def format_prompt(
        self,
        strategy: PromptStrategy | None = None,
        context: PromptContext | None = None,
    ) -> list[BaseMessage]:
        """Format the prompt with the given strategy and context.

        Args:
            strategy: Prompt strategy to use.
            context: Prompt context with retrieved content etc.

        Returns:
            List of formatted message objects.
        """
        strategy = strategy or self.default_strategy
        context = context or PromptContext()

        template = self.templates[strategy]

        # Format sources list
        sources_list = "\n".join(context.sources) if context.sources else "无"

        # Format conversation history
        chat_history_formatted = self._format_chat_history(context.chat_history)

        # Build input values
        input_values = {
            "retrieved_content": context.retrieved_content,
            "sources_list": sources_list,
            "chat_history_formatted": chat_history_formatted,
            "chat_history": self._to_langchain_messages(context.chat_history),
            "original_query": context.original_query,
            "knowledge_base_names": context.knowledge_base_names,
            "metadata": context.metadata,
        }

        messages = template.format_messages(**input_values)

        return messages

    def _format_chat_history(
        self,
        chat_history: list[tuple[str, str]],
    ) -> str:
        """Format conversation history as text.

        Args:
            chat_history: Conversation history.

        Returns:
            Formatted history string.
        """
        if not chat_history:
            return "（无历史对话）"

        formatted = []
        for i, (human, ai) in enumerate(chat_history[-6:], start=1):
            formatted.append(f"Q{i}: {human}")
            formatted.append(f"A{i}: {ai[:100]}..." if len(ai) > 100 else f"A{i}: {ai}")

        return "\n".join(formatted)

    def _to_langchain_messages(
        self,
        chat_history: list[tuple[str, str]],
    ) -> list[BaseMessage]:
        """Convert to LangChain message format.

        Args:
            chat_history: Conversation history.

        Returns:
            List of LangChain message objects.
        """
        messages = []
        for human, ai in chat_history:
            messages.append(HumanMessage(content=human))
            messages.append(AIMessage(content=ai))
        return messages


class KnowledgeBaseAwarePromptTemplate:
    """Knowledge-base aware prompt template builder.

    Enhances prompts with knowledge-base specific instructions
    for more contextual responses.

    Attributes:
        template_manager: Underlying prompt template manager.
    """

    def __init__(self, template_manager: PromptTemplateManager) -> None:
        """Initialize the knowledge-base aware template builder.

        Args:
            template_manager: Base prompt template manager.
        """
        self.template_manager = template_manager

    def build_contextual_prompt(
        self,
        base_strategy: PromptStrategy,
        query: str,
        retrieved_content: str,
        sources: list[str],
        chat_history: list[tuple[str, str]],
        kb_name: str | None = None,
        kb_description: str | None = None,
        kb_domain: str | None = None,
    ) -> list[BaseMessage]:
        """Build a knowledge-base contextualized prompt.

        Args:
            base_strategy: Base prompt strategy.
            query: User query.
            retrieved_content: Retrieved content.
            sources: Source list.
            chat_history: Conversation history.
            kb_name: Knowledge base name.
            kb_description: Knowledge base description.
            kb_domain: Knowledge base domain.

        Returns:
            List of formatted messages.
        """
        # Build system prompt enhancements
        system_enhancements = []

        if kb_name:
            system_enhancements.append(f"你正在回答关于「{kb_name}」的相关问题。")

        if kb_description:
            system_enhancements.append(f"知识库描述：{kb_description}")

        if kb_domain:
            domain_guidance = self._get_domain_guidance(kb_domain)
            system_enhancements.append(domain_guidance)

        # Build context
        context = PromptContext(
            retrieved_content=retrieved_content,
            sources=sources,
            chat_history=chat_history,
            original_query=query,
            knowledge_base_names=[kb_name] if kb_name else [],
        )

        # Get base template messages
        messages = self.template_manager.format_prompt(
            strategy=base_strategy,
            context=context,
        )

        # Inject knowledge-base specific enhancements
        if system_enhancements and messages:
            original_system = messages[0].content
            enhancement_text = "\n\n".join(system_enhancements)
            messages[0] = SystemMessage(
                content=original_system + "\n\n" + enhancement_text
            )

        return messages

    def _get_domain_guidance(self, domain: str) -> str:
        """Get domain-specific guidance.

        Args:
            domain: Knowledge base domain.

        Returns:
            Domain-specific guidance text.
        """
        domain_guidance = {
            "技术文档": (
                "这是一个技术文档知识库，回答时应注重准确性和完整性，"
                "使用专业术语时可附带解释。"
            ),
            "FAQ": (
                "这是一个常见问题解答知识库，回答应简洁明了，直接针对用户问题。"
            ),
            "产品手册": (
                "这是一个产品手册知识库，回答应包含具体的操作步骤和注意事项。"
            ),
            "政策规范": (
                "这是一个政策规范知识库，回答应引用具体条款，保持客观准确。"
            ),
            "培训资料": (
                "这是一个培训资料知识库，回答应注重教育性，可包含学习建议。"
            ),
        }

        return domain_guidance.get(
            domain,
            "请根据知识库的专业领域，提供准确、专业的回答。"
        )
