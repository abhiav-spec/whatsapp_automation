"""Search templates."""

from collections.abc import Sequence

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from modules.templates.constants.template_constants import APPROVED, DELETED
from modules.templates.validations.list_templates_validation import ListTemplatesInput
from shared.database.models.template import Template


async def list_templates(db: AsyncSession, filters: ListTemplatesInput) -> tuple[Sequence[Template], int]:
    rules = [Template.status != DELETED if filters.include_unapproved else Template.status == APPROVED]
    if filters.search:
        columns = (Template.name, Template.body)
        rules.append(or_(*(column.icontains(filters.search, autoescape=True) for column in columns)))
    total = await db.scalar(select(func.count()).select_from(Template).where(*rules)) or 0
    query = select(Template).where(*rules).order_by(Template.name, Template.language)
    return (await db.scalars(query.offset(filters.offset).limit(filters.page_size))).all(), total
