"""templates."""

from datetime import datetime
from typing import Any

from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from shared.database.models.base import Base, CreatedAt, UuidKey


class Template(Base):
    __tablename__ = "templates"

    id: Mapped[UuidKey]
    meta_template_id: Mapped[str]
    name: Mapped[str]
    language: Mapped[str]
    category: Mapped[str]
    status: Mapped[str]
    body: Mapped[str]
    components: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)
    synced_at: Mapped[datetime]
    created_at: Mapped[CreatedAt]
