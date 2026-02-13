"""Conversation service for managing chat sessions."""

import uuid
from datetime import datetime

from sqlalchemy import desc
from sqlalchemy.orm import Session

from core.domain.conversation import Conversation as DomainConversation
from core.errors import ConversationNotFoundError
from models.conversation import Conversation as ConversationModel


class ConversationService:
    """Service for conversation management."""

    def __init__(self, db: Session) -> None:
        """
        Initialize conversation service.

        Args:
            db: Database session
        """
        self.db = db

    def list_conversations(self, user_id: str, keyword: str | None = None) -> list[DomainConversation]:
        """
        Get user's conversation list.

        Args:
            user_id: User ID
            keyword: Search keyword (optional)

        Returns:
            list[DomainConversation]: List of conversations
        """
        query = self.db.query(ConversationModel).filter(ConversationModel.user_id == user_id)

        # Apply keyword filter if provided
        if keyword:
            query = query.filter(ConversationModel.name.ilike(f"%{keyword}%"))

        # Order by updated_at descending
        query = query.order_by(desc(ConversationModel.updated_at))

        conversations = query.all()
        return [self._to_domain(conv) for conv in conversations]

    def create_conversation(self, user_id: str, name: str) -> DomainConversation:
        """
        Create a new conversation.

        Args:
            user_id: User ID
            name: Conversation name

        Returns:
            DomainConversation: Created conversation
        """
        conversation_id = str(uuid.uuid4())
        now = int(datetime.now().timestamp())

        conversation = ConversationModel(
            id=conversation_id, user_id=user_id, name=name, created_at=now, updated_at=now
        )

        self.db.add(conversation)
        self.db.commit()
        self.db.refresh(conversation)

        return self._to_domain(conversation)

    def get_conversation(self, conversation_id: str, user_id: str) -> DomainConversation:
        """
        Get conversation by ID.

        Args:
            conversation_id: Conversation ID
            user_id: User ID (for permission check)

        Returns:
            DomainConversation: Conversation

        Raises:
            ConversationNotFoundError: If conversation not found or not owned by user
        """
        conversation = (
            self.db.query(ConversationModel)
            .filter(ConversationModel.id == conversation_id, ConversationModel.user_id == user_id)
            .first()
        )

        if not conversation:
            raise ConversationNotFoundError(f"Conversation '{conversation_id}' not found")

        return self._to_domain(conversation)

    def rename_conversation(self, conversation_id: str, user_id: str, name: str) -> DomainConversation:
        """
        Rename a conversation.

        Args:
            conversation_id: Conversation ID
            user_id: User ID (for permission check)
            name: New conversation name

        Returns:
            DomainConversation: Updated conversation

        Raises:
            ConversationNotFoundError: If conversation not found
        """
        conversation = (
            self.db.query(ConversationModel)
            .filter(ConversationModel.id == conversation_id, ConversationModel.user_id == user_id)
            .first()
        )

        if not conversation:
            raise ConversationNotFoundError(f"Conversation '{conversation_id}' not found")

        conversation.name = name
        conversation.updated_at = int(datetime.now().timestamp())

        self.db.commit()
        self.db.refresh(conversation)

        return self._to_domain(conversation)

    def delete_conversation(self, conversation_id: str, user_id: str) -> None:
        """
        Delete a conversation (cascade deletes messages).

        Args:
            conversation_id: Conversation ID
            user_id: User ID (for permission check)

        Raises:
            ConversationNotFoundError: If conversation not found
        """
        conversation = (
            self.db.query(ConversationModel)
            .filter(ConversationModel.id == conversation_id, ConversationModel.user_id == user_id)
            .first()
        )

        if not conversation:
            raise ConversationNotFoundError(f"Conversation '{conversation_id}' not found")

        self.db.delete(conversation)
        self.db.commit()

    def update_conversation_timestamp(self, conversation_id: str) -> None:
        """
        Update conversation's updated_at timestamp.

        Args:
            conversation_id: Conversation ID
        """
        conversation = self.db.query(ConversationModel).filter(ConversationModel.id == conversation_id).first()

        if conversation:
            conversation.updated_at = int(datetime.now().timestamp())
            self.db.commit()

    def _to_domain(self, conversation: ConversationModel) -> DomainConversation:
        """
        Convert database model to domain model.

        Args:
            conversation: Conversation database model

        Returns:
            DomainConversation: Conversation domain model
        """
        return DomainConversation(
            id=conversation.id,
            user_id=conversation.user_id,
            name=conversation.name,
            created_at=conversation.created_at,
            updated_at=conversation.updated_at,
        )
