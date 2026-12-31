"""Read one template."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from shared.database.models.template import Template


async def find_template(db: AsyncSession, template_id: UUID) -> Template | None:
    return await db.get(Template, template_id)
