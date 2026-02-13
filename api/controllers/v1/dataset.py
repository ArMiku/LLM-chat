"""Dataset management endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from controllers.dependencies import get_current_user, get_dataset_service
from controllers.schemas.common import ApiResponse
from controllers.schemas.dataset import DatasetResponse, DatasetsResponse
from core.domain.user import User
from services.dataset_service import DatasetService

router = APIRouter(prefix="/datasets", tags=["Dataset"])


@router.get("", response_model=ApiResponse[DatasetsResponse])
async def list_datasets(
    current_user: Annotated[User, Depends(get_current_user)],
    dataset_service: Annotated[DatasetService, Depends(get_dataset_service)],
    page: int = Query(1, description="Page number"),
    page_size: int = Query(20, description="Page size"),
) -> ApiResponse[DatasetsResponse]:
    """
    Get user's dataset list.

    Args:
        current_user: Current authenticated user
        dataset_service: Dataset service
        page: Page number
        page_size: Page size

    Returns:
        ApiResponse: Dataset list with pagination
    """
    datasets = await dataset_service.list_datasets(user_id=current_user.id)

    # Apply pagination
    total = len(datasets)
    start = (page - 1) * page_size
    end = start + page_size
    paginated_datasets = datasets[start:end]

    dataset_responses = [
        DatasetResponse(
            id=ds.id,
            name=ds.name,
            description=ds.description,
            document_count=ds.document_count,
            word_count=ds.word_count,
            created_at=ds.created_at,
            updated_at=ds.updated_at,
        )
        for ds in paginated_datasets
    ]

    response_data = DatasetsResponse(
        page=page,
        page_size=page_size,
        total=total,
        has_more=end < total,
        data=dataset_responses,
    )

    return ApiResponse.success(data=response_data, message="Query successful")


@router.post("/sync", response_model=ApiResponse[dict])
async def sync_datasets(
    current_user: Annotated[User, Depends(get_current_user)],
    dataset_service: Annotated[DatasetService, Depends(get_dataset_service)],
) -> ApiResponse[dict]:
    """
    Sync datasets from Dify knowledge base.

    Args:
        current_user: Current authenticated user
        dataset_service: Dataset service

    Returns:
        ApiResponse: Sync result with count
    """
    synced_count = await dataset_service.sync_from_dify(user_id=current_user.id)

    return ApiResponse.success(
        data={"synced_count": synced_count},
        message=f"Successfully synced {synced_count} datasets",
    )
