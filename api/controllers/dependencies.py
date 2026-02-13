"""Dependency injection for FastAPI."""

from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from configs.config import get_settings
from core.domain.user import User
from core.errors import AuthenticationError
from core.helper.auth import JWTHelper
from extensions.ext_database import get_db
from libs.dify.client import DifyClient
from libs.langchain.chain_builder import ChainBuilder
from libs.langchain.rag import (
    DifyRetrievalConfig,
    DifyRetrievalService,
    RetrievalModelConfig,
    SearchMethod,
)
from libs.llm.factory import LLMFactory
from services.chat_service import ChatService
from services.conversation_service import ConversationService
from services.dataset_service import DatasetService
from services.enhanced_chat_service import EnhancedChatService
from services.user_service import UserService

settings = get_settings()
security = HTTPBearer()


def get_jwt_helper() -> JWTHelper:
    """
    Get JWT helper instance.

    Returns:
        JWTHelper: JWT helper
    """
    return JWTHelper()


def get_user_service(db: Annotated[Session, Depends(get_db)]) -> UserService:
    """
    Get user service instance.

    Args:
        db: Database session

    Returns:
        UserService: User service
    """
    jwt_helper = get_jwt_helper()
    return UserService(db=db, jwt_helper=jwt_helper)


def get_conversation_service(db: Annotated[Session, Depends(get_db)]) -> ConversationService:
    """
    Get conversation service instance.

    Args:
        db: Database session

    Returns:
        ConversationService: Conversation service
    """
    return ConversationService(db=db)


def get_llm_factory() -> LLMFactory:
    """
    Get LLM factory instance.

    Returns:
        LLMFactory: LLM factory
    """
    config = {
        "DEEPSEEK_API_KEY": settings.DEEPSEEK_API_KEY,
        "DEEPSEEK_API_BASE": settings.DEEPSEEK_API_BASE,
        "OPENAI_API_KEY": settings.OPENAI_API_KEY,
        "OPENAI_API_BASE": settings.OPENAI_API_BASE,
        "ANTHROPIC_API_KEY": settings.ANTHROPIC_API_KEY,
        "DEFAULT_MODEL": settings.DEFAULT_MODEL,
    }
    return LLMFactory(config=config)


def get_dify_client() -> DifyClient:
    """
    Get Dify client instance.

    Returns:
        DifyClient: Dify client
    """
    return DifyClient(api_base=settings.DIFY_API_BASE, api_key=settings.DIFY_API_KEY)


def get_chain_builder() -> ChainBuilder:
    """
    Get LangChain chain builder instance.

    Returns:
        ChainBuilder: Chain builder
    """
    llm_factory = get_llm_factory()
    return ChainBuilder(llm_factory=llm_factory)


def get_chat_service(
    db: Annotated[Session, Depends(get_db)],
    chain_builder: Annotated[ChainBuilder, Depends(get_chain_builder)],
    dify_client: Annotated[DifyClient, Depends(get_dify_client)],
    conversation_service: Annotated[ConversationService, Depends(get_conversation_service)],
) -> ChatService:
    """
    Get chat service instance.

    Args:
        db: Database session
        chain_builder: Chain builder
        dify_client: Dify client
        conversation_service: Conversation service

    Returns:
        ChatService: Chat service
    """
    return ChatService(
        db=db, chain_builder=chain_builder, dify_client=dify_client, conversation_service=conversation_service
    )


def get_rag_config() -> dict:
    """
    Get RAG configuration from settings.

    Returns:
        dict: RAG configuration dictionary
    """
    settings = get_settings()
    return {
        "enable_query_rewrite": settings.RAG_ENABLE_QUERY_REWRITE,
        "top_k": settings.RAG_TOP_K,
        "score_threshold": settings.RAG_SCORE_THRESHOLD,
        "prompt_strategy": settings.RAG_PROMPT_STRATEGY,
        "enable_postprocessing": settings.RAG_ENABLE_POSTPROCESSING,
        "max_context_length": settings.RAG_MAX_CONTEXT_LENGTH,
    }


def get_dify_retrieval_service() -> DifyRetrievalService:
    """
    Get Dify retrieval service instance for RAG.

    Returns:
        DifyRetrievalService: Dify retrieval service
    """
    settings = get_settings()
    config = DifyRetrievalConfig(
        api_base=settings.DIFY_API_BASE,
        api_key=settings.DIFY_API_KEY,
        default_retrieval_model=RetrievalModelConfig(
            search_method=SearchMethod(settings.RAG_SEARCH_METHOD),
            top_k=settings.RAG_TOP_K,
            score_threshold=settings.RAG_SCORE_THRESHOLD,
        ),
    )
    return DifyRetrievalService(config)


def get_enhanced_chat_service(
    db: Annotated[Session, Depends(get_db)],
    chain_builder: Annotated[ChainBuilder, Depends(get_chain_builder)],
    dify_client: Annotated[DifyClient, Depends(get_dify_client)],
    conversation_service: Annotated[ConversationService, Depends(get_conversation_service)],
) -> EnhancedChatService:
    """
    Get enhanced chat service instance with full RAG support.

    Args:
        db: Database session
        chain_builder: Chain builder
        dify_client: Dify client
        conversation_service: Conversation service

    Returns:
        EnhancedChatService: Enhanced chat service with RAG capabilities
    """
    rag_config = get_rag_config()
    return EnhancedChatService(
        db=db,
        chain_builder=chain_builder,
        dify_client=dify_client,
        conversation_service=conversation_service,
        rag_config=rag_config,
    )


def get_dataset_service(
    db: Annotated[Session, Depends(get_db)], dify_client: Annotated[DifyClient, Depends(get_dify_client)]
) -> DatasetService:
    """
    Get dataset service instance.

    Args:
        db: Database session
        dify_client: Dify client

    Returns:
        DatasetService: Dataset service
    """
    return DatasetService(db=db, dify_client=dify_client)


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(security)],
    user_service: Annotated[UserService, Depends(get_user_service)],
) -> User:
    """
    Get current authenticated user.

    Args:
        credentials: HTTP authorization credentials
        user_service: User service

    Returns:
        User: Current user

    Raises:
        HTTPException: If authentication fails
    """
    token = credentials.credentials

    try:
        user = user_service.get_current_user(token)
        return user
    except AuthenticationError as e:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(e))
