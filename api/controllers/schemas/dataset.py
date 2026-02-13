"""Dataset management schemas."""

from pydantic import BaseModel


class DatasetResponse(BaseModel):
    """Dataset response."""

    id: str
    name: str
    description: str | None = None
    document_count: int
    word_count: int
    created_at: int
    updated_at: int


class DatasetsResponse(BaseModel):
    """Datasets list response."""

    page: int
    page_size: int
    total: int
    has_more: bool
    data: list[DatasetResponse]


class ModelInfo(BaseModel):
    """Model information."""

    id: str
    name: str
    description: str | None = None
    support_reasoning: bool
    support_search: bool


class ModelProvider(BaseModel):
    """Model provider information."""

    id: str
    name: str
    icon: str | None = None
    models: list[ModelInfo]
