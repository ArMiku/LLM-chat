"""Dataset domain model."""


class Dataset:
    """Dataset domain model."""

    def __init__(
        self,
        id: str,
        user_id: str,
        name: str,
        dify_dataset_id: str,
        created_at: int,
        updated_at: int,
        description: str | None = None,
        document_count: int = 0,
        word_count: int = 0,
    ):
        self.id = id
        self.user_id = user_id
        self.name = name
        self.description = description
        self.document_count = document_count
        self.word_count = word_count
        self.dify_dataset_id = dify_dataset_id
        self.created_at = created_at
        self.updated_at = updated_at

    def __repr__(self) -> str:
        return f"Dataset(id={self.id}, name={self.name})"
