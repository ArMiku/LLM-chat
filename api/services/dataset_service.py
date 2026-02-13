"""Dataset service for managing knowledge base datasets."""

import time

from sqlalchemy.orm import Session

from core.domain.dataset import Dataset as DatasetDomain
from core.logger import logInfo
from libs.dify.client import DifyClient
from models.dataset import Dataset as DatasetModel


class DatasetService:
    """Service for dataset management."""

    def __init__(self, db: Session, dify_client: DifyClient) -> None:
        """
        Initialize dataset service.

        Args:
            db: Database session
            dify_client: Dify API client
        """
        self.db = db
        self.dify = dify_client

    async def list_datasets(self, user_id: str) -> list[DatasetDomain]:
        """
        Get user's dataset list.

        Args:
            user_id: User ID

        Returns:
            list[DatasetDomain]: List of datasets
        """
        datasets = self.db.query(DatasetModel).filter(DatasetModel.user_id == user_id).all()

        return [
            DatasetDomain(
                id=ds.id,
                user_id=ds.user_id,
                name=ds.name,
                description=ds.description,
                document_count=ds.document_count,
                word_count=ds.word_count,
                dify_dataset_id=ds.dify_dataset_id,
                created_at=ds.created_at,
                updated_at=ds.updated_at,
            )
            for ds in datasets
        ]

    async def sync_from_dify(self, user_id: str) -> int:
        """
        Sync datasets from Dify.

        Args:
            user_id: User ID

        Returns:
            int: Number of datasets synced
        """
        logInfo(f"Starting dataset sync for user {user_id}")

        # Fetch all datasets from Dify
        all_datasets = []
        page = 1
        limit = 100

        while True:
            response = await self.dify.list_datasets(page=page, limit=limit)
            datasets = response.get("data", [])
            all_datasets.extend(datasets)

            if not response.get("has_more", False):
                break
            page += 1

        logInfo(f"Fetched {len(all_datasets)} datasets from Dify")

        # Get existing datasets from database
        existing_datasets = (
            self.db.query(DatasetModel).filter(DatasetModel.user_id == user_id).all()
        )
        existing_dify_ids = {ds.dify_dataset_id for ds in existing_datasets}

        # Sync datasets
        synced_count = 0
        current_time = int(time.time())

        for dify_dataset in all_datasets:
            dify_id = dify_dataset["id"]

            if dify_id in existing_dify_ids:
                # Update existing dataset
                dataset = next(
                    (ds for ds in existing_datasets if ds.dify_dataset_id == dify_id), None
                )
                if dataset:
                    dataset.name = dify_dataset["name"]
                    dataset.description = dify_dataset.get("description")
                    dataset.document_count = dify_dataset.get("document_count", 0)
                    dataset.word_count = dify_dataset.get("word_count", 0)
                    dataset.updated_at = current_time
                    synced_count += 1
            else:
                # Create new dataset
                new_dataset = DatasetModel(
                    id=dify_id,
                    user_id=user_id,
                    name=dify_dataset["name"],
                    description=dify_dataset.get("description"),
                    document_count=dify_dataset.get("document_count", 0),
                    word_count=dify_dataset.get("word_count", 0),
                    dify_dataset_id=dify_id,
                    created_at=dify_dataset.get("created_at", current_time),
                    updated_at=current_time,
                )
                self.db.add(new_dataset)
                synced_count += 1

        self.db.commit()
        logInfo(f"Synced {synced_count} datasets for user {user_id}")

        return synced_count
