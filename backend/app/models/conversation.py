"""Conversation model."""

import json
from datetime import datetime
from uuid import uuid4

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Conversation(Base):
    """Conversation model for RAG session history."""

    __tablename__ = "conversations"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4()),
    )
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id"),
        nullable=False,
    )
    session_id: Mapped[str] = mapped_column(
        String(36),
        nullable=False,
        index=True,
    )
    messages: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default="[]",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False,
    )

    # Relationships
    user: Mapped["User"] = relationship(
        "User",
        back_populates="conversations",
    )

    def get_messages(self) -> list[dict]:
        """Parse messages JSON to list."""
        return json.loads(self.messages)

    def add_message(self, role: str, content: str) -> None:
        """Add a message to the conversation."""
        messages = self.get_messages()
        messages.append({"role": role, "content": content})
        self.messages = json.dumps(messages, ensure_ascii=False)

    def __repr__(self) -> str:
        return f"<Conversation {self.session_id}>"


# Import User for relationship type hints
from app.models.user import User  # noqa: E402, F401
