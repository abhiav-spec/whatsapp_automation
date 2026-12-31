"""For the campaigns module: one template. The caller opens the transaction."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.templates.dto.list_templates_dto import TemplateDto
from modules.templates.repositories.get_template_repository import find_template


async def get_template(db: AsyncSession, template_id: UUID) -> TemplateDto | None:
    template = await find_template(db, template_id)
    return TemplateDto.of(template) if template else None
