"""Lock the account before a change, so that two changes cannot mix."""

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from shared.database.models.whatsapp_account import WhatsAppAccount


async def lock_account(db: AsyncSession, phone_number_id: str) -> WhatsAppAccount:
    """The first time, the row is added with the limit of a new account."""
    await db.execute(insert(WhatsAppAccount).values(phone_number_id=phone_number_id).on_conflict_do_nothing())
    query = select(WhatsAppAccount).where(WhatsAppAccount.phone_number_id == phone_number_id)
    return (await db.scalars(query.with_for_update().execution_options(populate_existing=True))).one()
