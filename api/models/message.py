"""Message database model."""

from sqlalchemy import BigInteger, Boolean, Column, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSON

from models.base import Base


class Message(Base):
    """Message model for chat messages."""

    __tablename__ = "messages"

    id = Column(String(36), primary_key=True)
    conversation_id = Column(
        String(36), ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    role = Column(String(20), nullable=False)  # 'user' or 'assistant'
    content = Column(Text, nullable=False)
    reasoning_content = Column(Text, nullable=True)
    finish_reason = Column(String(32), nullable=True)
    model = Column(String(50), nullable=True)
    enable_reasoning = Column(Boolean, default=False)
    enable_search = Column(Boolean, default=False)
    dataset_ids = Column(JSON, nullable=True)  # Store array of dataset IDs
    created_at = Column(BigInteger, nullable=False, index=True)

    def __repr__(self) -> str:
        return f"<Message(id={self.id}, role={self.role})>"
