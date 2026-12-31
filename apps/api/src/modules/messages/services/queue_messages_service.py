"""For the campaigns module: put messages into the queue, count them, cancel them.

The caller opens the transaction. Sending them comes with the rest of this module.
"""

from collections.abc import Collection, Iterable
from itertools import batched
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.messages.repositories import message_repository
from shared.database.models.message import MessageStatus

BATCH = 5000


async def queue_messages(
    db: AsyncSession,
    campaign_id: UUID,
    messages: Iterable[tuple[UUID, dict[str, str]]],
    *,
    is_test: bool = False,
) -> None:
    """Each message is a customer and the values of the variables."""
    rows = (
        {"campaign_id": campaign_id, "contact_id": contact_id, "variables": variables, "is_test": is_test}
        for contact_id, variables in messages
    )
    for batch in batched(rows, BATCH):
        await message_repository.add_messages(db, batch)


async def count_messages(db: AsyncSession, campaign_id: UUID) -> dict[MessageStatus, int]:
    return await message_repository.count_by_status(db, campaign_id)


async def count_test_messages(db: AsyncSession, campaign_id: UUID) -> int:
    return await message_repository.count_tests(db, campaign_id)


async def cancel_messages(db: AsyncSession, campaign_ids: Collection[UUID]) -> None:
    """Only messages that wait. One that is already on its way cannot be called back."""
    await message_repository.skip_queued(db, campaign_ids, "campaign_cancelled")


async def campaigns_still_sending(db: AsyncSession, campaign_ids: Collection[UUID]) -> set[UUID]:
    return await message_repository.campaigns_with_work(db, campaign_ids)
