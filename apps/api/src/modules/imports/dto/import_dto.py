"""One upload and its totals."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from shared.database.models.import_file import ImportStatus


class ImportDto(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    file_name: str
    status: ImportStatus
    total_rows: int
    added_rows: int
    merged_rows: int
    rejected_rows: int
    error: str | None  # why it failed
    created_at: datetime
    completed_at: datetime | None
