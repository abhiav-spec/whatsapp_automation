"""Rows that could not be saved, with the reason."""

from collections.abc import Sequence
from datetime import timedelta
from uuid import UUID

from sqlalchemy import delete, func, insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from shared.database.models.import_file import ImportRejection


async def add_rejections(db: AsyncSession, rows: Sequence[dict]) -> None:
    if rows:
        await db.execute(insert(ImportRejection), rows)


async def list_rejections(db: AsyncSession, import_id: UUID) -> Sequence[ImportRejection]:
    query = select(ImportRejection).where(ImportRejection.import_id == import_id)
    return (await db.scalars(query.order_by(ImportRejection.row_number))).all()


async def delete_rejections_older_than(db: AsyncSession, age: timedelta) -> None:
    await db.execute(delete(ImportRejection).where(ImportRejection.created_at < func.now() - age))


async def clear_rejections_of_phone(db: AsyncSession, phone: str) -> None:
    digits = func.regexp_replace(ImportRejection.raw_phone, "[^0-9]", "", "g")
    await db.execute(
        update(ImportRejection)
        .where(func.right(digits, 10) == phone[-10:])
        .values(raw_name=None, raw_phone=None)
    )
