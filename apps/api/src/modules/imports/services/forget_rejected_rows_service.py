"""When a customer is erased, their number must not stay in the rejected rows either."""

from sqlalchemy.ext.asyncio import AsyncSession

from modules.imports.repositories.rejections_repository import clear_rejections_of_phone


async def forget_rejected_rows(db: AsyncSession, phone: str) -> None:
    await clear_rejections_of_phone(db, phone)
