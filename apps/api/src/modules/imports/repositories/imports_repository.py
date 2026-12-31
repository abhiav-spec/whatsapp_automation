"""One row per uploaded file."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import func, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from shared.database.models.import_file import ImportFile, ImportStatus


async def add_import(db: AsyncSession, import_file: ImportFile) -> None:
    db.add(import_file)
    await db.flush()


async def find_import(db: AsyncSession, import_id: UUID) -> ImportFile | None:
    return await db.get(ImportFile, import_id)


async def lock_running_import(db: AsyncSession, import_id: UUID) -> ImportFile | None:
    """Return nothing if it is finished, or if another task holds it."""
    query = select(ImportFile).where(ImportFile.id == import_id, ImportFile.status == ImportStatus.PROCESSING)
    return await db.scalar(
        query.with_for_update(skip_locked=True), execution_options={"populate_existing": True}
    )


async def wait_for_other_imports(db: AsyncSession) -> None:
    """Only one file is saved at a time, so two files with the same people cannot block each other."""
    await db.execute(text("select pg_advisory_xact_lock(hashtext('imports'))"))


async def mark_failed(db: AsyncSession, import_id: UUID, error: str) -> None:
    await db.execute(
        update(ImportFile)
        .where(ImportFile.id == import_id, ImportFile.status == ImportStatus.PROCESSING)
        .values(status=ImportStatus.FAILED, error=error, completed_at=func.now())
    )


async def database_time(db: AsyncSession) -> datetime:
    return await db.scalar(select(func.now()))
