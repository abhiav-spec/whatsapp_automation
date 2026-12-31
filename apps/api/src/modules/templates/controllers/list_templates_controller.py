"""GET /templates"""

from typing import Annotated

from fastapi import Query

from modules.templates.dto.list_templates_dto import TemplateDto
from modules.templates.services.list_templates_service import list_templates
from modules.templates.validations.list_templates_validation import ListTemplatesInput
from shared.database.session import Db
from shared.dto.page_dto import PageDto
from shared.middleware.require_role import AnyUser


async def list_templates_controller(
    filters: Annotated[ListTemplatesInput, Query()], _user: AnyUser, db: Db
) -> PageDto[TemplateDto]:
    templates, total = await list_templates(db, filters)
    items = [TemplateDto.of(template) for template in templates]
    return PageDto(items=items, total=total, page=filters.page, page_size=filters.page_size)
