"""Add finish_reason to messages.

Revision ID: 002_finish_reason_messages
Revises: 001_initial
Create Date: 2026-02-13

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "002_finish_reason_messages"
down_revision: Union[str, None] = "001_initial"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add finish_reason column to messages table."""
    op.add_column("messages", sa.Column("finish_reason", sa.String(length=32), nullable=True))


def downgrade() -> None:
    """Remove finish_reason column from messages table."""
    op.drop_column("messages", "finish_reason")
