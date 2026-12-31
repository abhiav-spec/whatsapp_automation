"""One template in the list."""

from datetime import datetime
from typing import Self
from uuid import UUID

from pydantic import BaseModel

from modules.templates.constants.template_constants import Problem
from modules.templates.utils.template_parts_util import button_texts, find_problem, part_text
from modules.templates.utils.template_variables_util import find_variables
from shared.database.models.template import Template


class TemplateDto(BaseModel):
    id: UUID
    name: str
    language: str
    category: str
    status: str
    header: str
    body: str
    footer: str
    buttons: list[str]
    variables: list[str]  # of the body, such as ["1", "2"]
    can_use: bool
    problem: Problem | None  # why a campaign cannot use it
    synced_at: datetime

    @classmethod
    def of(cls, template: Template) -> Self:
        problem = find_problem(template.status, template.category, template.components)
        return cls(
            id=template.id,
            name=template.name,
            language=template.language,
            category=template.category,
            status=template.status,
            header=part_text(template.components, "HEADER"),
            body=template.body,
            footer=part_text(template.components, "FOOTER"),
            buttons=button_texts(template.components),
            variables=find_variables(template.body),
            can_use=problem is None,
            problem=problem,
            synced_at=template.synced_at,
        )
