"""Model provider endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends

from controllers.dependencies import get_current_user, get_llm_factory
from controllers.schemas.common import ApiResponse
from controllers.schemas.dataset import ModelInfo, ModelProvider
from core.domain.user import User
from libs.llm.factory import LLMFactory

router = APIRouter(prefix="/models", tags=["Model"])


@router.get("/providers", response_model=ApiResponse[list[ModelProvider]])
async def list_model_providers(
    current_user: Annotated[User, Depends(get_current_user)],
    llm_factory: Annotated[LLMFactory, Depends(get_llm_factory)],
) -> ApiResponse[list[ModelProvider]]:
    """
    Get available model providers and their models.

    Args:
        current_user: Current authenticated user
        llm_factory: LLM factory

    Returns:
        ApiResponse: List of model providers
    """
    available_models = llm_factory.get_available_models()

    providers = []
    for provider_id, models in available_models.items():
        # Map provider IDs to display names
        provider_names = {"deepseek": "DeepSeek", "openai": "OpenAI", "anthropic": "Anthropic"}

        model_infos = [
            ModelInfo(
                id=model,
                name=model,
                description=None,
                support_reasoning=True,  # Simplified for now
                support_search=False,
            )
            for model in models
        ]

        providers.append(
            ModelProvider(
                id=provider_id, name=provider_names.get(provider_id, provider_id), icon=None, models=model_infos
            )
        )

    return ApiResponse.success(data=providers, message="Query successful")
