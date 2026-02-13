"""Conversation database model."""

from sqlalchemy import BigInteger, Column, ForeignKey, String

from models.base import Base


class Conversation(Base):
    """Conversation model for chat sessions."""

    __tablename__ = "conversations"

    id = Column(String(36), primary_key=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(200), nullable=False)
    created_at = Column(BigInteger, nullable=False, index=True)
    updated_at = Column(BigInteger, nullable=False, index=True)

    def __repr__(self) -> str:
        return f"<Conversation(id={self.id}, name={self.name})>"
