"""Load all saved templates for a sync."""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.database.models.template import Template

SYNC_LOCK = 7201  # any fixed number that no other lock uses


async def lock_templates(db: AsyncSession) -> dict[tuple[str, str], Template]:
    """By name and language. A second sync waits here until the first one is saved."""
    await db.execute(select(func.pg_advisory_xact_lock(SYNC_LOCK)))
    return {(row.name, row.language): row for row in await db.scalars(select(Template))}
