"""Tags to customer list."""

from collections.abc import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from modules.campaigns.validations.campaign_input import Audience
from modules.contacts.repositories.audience_repository import Person
from modules.contacts.services.audience_service import list_audience


async def find_customers(
    db: AsyncSession, audience: Audience, *, lock_granted: bool = False
) -> Sequence[Person]:
    """An audience that was not chosen yet is empty. It never means everybody."""
    if audience.is_empty:
        return []
    tag_ids = None if audience.all_customers else audience.tag_ids
    return await list_audience(db, tag_ids, needs_all_tags=audience.match == "all", lock_granted=lock_granted)
