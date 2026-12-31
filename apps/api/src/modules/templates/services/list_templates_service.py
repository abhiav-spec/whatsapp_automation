"""One page of saved templates."""

from collections.abc import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from modules.templates.repositories import list_templates_repository
from modules.templates.validations.list_templates_validation import ListTemplatesInput
from shared.database.models.template import Template


async def list_templates(db: AsyncSession, filters: ListTemplatesInput) -> tuple[Sequence[Template], int]:
    async with db.begin():
        return await list_templates_repository.list_templates(db, filters)
