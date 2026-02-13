"""Dataset database model."""

from sqlalchemy import BigInteger, Column, ForeignKey, Integer, String, Text

from models.base import Base


class Dataset(Base):
    """Dataset model for knowledge base datasets."""

    __tablename__ = "datasets"

    id = Column(String(36), primary_key=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    document_count = Column(Integer, default=0)
    word_count = Column(Integer, default=0)
    dify_dataset_id = Column(String(100), nullable=False, index=True)
    created_at = Column(BigInteger, nullable=False)
    updated_at = Column(BigInteger, nullable=False)

    def __repr__(self) -> str:
        return f"<Dataset(id={self.id}, name={self.name})>"
