"""Conversation domain model."""

from datetime import datetime


class Conversation:
    """Conversation domain model."""

    def __init__(
        self,
        id: str,
        user_id: str,
        name: str,
        created_at: int,
        updated_at: int,
    ):
        self.id = id
        self.user_id = user_id
        self.name = name
        self.created_at = created_at
        self.updated_at = updated_at

    def rename(self, new_name: str) -> None:
        """
        Rename the conversation.

        Args:
            new_name: New conversation name
        """
        self.name = new_name
        self.updated_at = int(datetime.now().timestamp())

    def __repr__(self) -> str:
        return f"Conversation(id={self.id}, name={self.name})"
