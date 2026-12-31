"""Read the saved account."""

from sqlalchemy.ext.asyncio import AsyncSession

from shared.database.models.whatsapp_account import WhatsAppAccount


async def find_account(db: AsyncSession, phone_number_id: str) -> WhatsAppAccount | None:
    return await db.get(WhatsAppAccount, phone_number_id)
