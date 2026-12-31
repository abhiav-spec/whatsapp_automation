"""Checks shared by several campaign services. The caller opens the transaction."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.templates.dto.list_templates_dto import TemplateDto
from modules.templates.services.get_template_service import get_template
from shared.errors.app_errors import RuleBroken


async def get_usable_template(db: AsyncSession, template_id: UUID) -> TemplateDto:
    template = await get_template(db, template_id)
    if template is None:
        raise RuleBroken("This template does not exist.", code="unknown_template")
    if not template.can_use:
        raise RuleBroken("This template cannot be used now. Choose another one.", code="template_problem")
    return template
