"""imports, import_rejections."""

from datetime import datetime
from enum import StrEnum
from uuid import UUID

from sqlalchemy import BigInteger, Enum, FetchedValue, ForeignKey, Identity
from sqlalchemy.orm import Mapped, mapped_column

from shared.database.models.base import Base, CreatedAt, UuidKey


class ImportStatus(StrEnum):
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


import_status_type = Enum(
    ImportStatus, name="import_status", values_callable=lambda values: [v.value for v in values]
)


class ImportFile(Base):
    __tablename__ = "imports"

    id: Mapped[UuidKey]
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    file_name: Mapped[str]
    status: Mapped[ImportStatus] = mapped_column(import_status_type, server_default=FetchedValue())
    total_rows: Mapped[int] = mapped_column(server_default=FetchedValue())
    added_rows: Mapped[int] = mapped_column(server_default=FetchedValue())
    merged_rows: Mapped[int] = mapped_column(server_default=FetchedValue())
    rejected_rows: Mapped[int] = mapped_column(server_default=FetchedValue())
    error: Mapped[str | None]
    created_at: Mapped[CreatedAt]
    completed_at: Mapped[datetime | None]


class ImportRejection(Base):
    __tablename__ = "import_rejections"

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    import_id: Mapped[UUID] = mapped_column(ForeignKey("imports.id"))
    row_number: Mapped[int]
    raw_name: Mapped[str | None]
    raw_phone: Mapped[str | None]
    reason: Mapped[str]
    created_at: Mapped[CreatedAt]
