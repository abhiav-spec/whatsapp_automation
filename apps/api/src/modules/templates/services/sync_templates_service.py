"""Copy all templates from Meta. Nothing is saved unless Meta sent the complete list."""

from collections.abc import Iterable

from sqlalchemy.ext.asyncio import AsyncSession

from modules.audit_logs.constants.audit_actions import AuditAction
from modules.audit_logs.services.write_audit_log_service import write_audit_log
from modules.templates.constants.template_constants import APPROVED, DELETED
from modules.templates.dto.sync_templates_dto import SyncTemplatesDto
from modules.templates.repositories.sync_templates_repository import lock_templates
from modules.templates.utils.template_parts_util import part_text
from shared.database.models.template import Template
from shared.errors.app_errors import NotAvailable, RuleBroken
from shared.middleware.authenticate import CurrentUser
from shared.utils.time_util import now
from shared.whatsapp.client import MetaTemplate, Refused, WhatsAppClient, WhatsAppError


async def sync_for_admin(
    db: AsyncSession, admin: CurrentUser, whatsapp: WhatsAppClient | None, ip_address: str | None
) -> SyncTemplatesDto:
    if whatsapp is None:
        raise RuleBroken("WhatsApp is not set up yet.", code="whatsapp_not_set_up")
    try:
        templates = await whatsapp.get_templates()
    except Refused:
        raise RuleBroken(
            "Meta refused. Look at the WhatsApp settings page.", code="whatsapp_refused"
        ) from None
    except WhatsAppError:
        raise NotAvailable("Meta did not answer. Please try again.", code="whatsapp_no_answer") from None
    async with db.begin():
        result = await save_templates(db, templates)
        write_audit_log(
            db,
            AuditAction.TEMPLATES_SYNCED,
            user_id=admin.id,
            record_type="template",
            ip_address=ip_address,
            details=result.model_dump(),
        )
    return result


async def save_templates(db: AsyncSession, templates: Iterable[MetaTemplate]) -> SyncTemplatesDto:
    """The caller opens the transaction. Old campaigns need their template, so no row is deleted."""
    found = _one_for_each_name(templates)
    saved = await lock_templates(db)
    added = changed = removed = 0
    for key, template in found.items():
        row = saved.get(key)
        if row is None:
            db.add(row := Template(name=template.name, language=template.language))
            added += 1
        elif _values_of(row) != _values_of(template):
            changed += 1
        row.meta_template_id, row.category, row.status, row.components = _values_of(template)
        row.body = part_text(template.components, "BODY")
        row.synced_at = now()
    for key, row in saved.items():
        if key not in found and row.status != DELETED:
            row.status, row.synced_at = DELETED, now()
            removed += 1
    return SyncTemplatesDto(
        total=len(found),
        approved=sum(template.status == APPROVED for template in found.values()),
        added=added,
        changed=changed,
        removed=removed,
    )


def _values_of(template: Template | MetaTemplate) -> tuple:
    meta_id = template.id if isinstance(template, MetaTemplate) else template.meta_template_id
    return meta_id, template.category, template.status, template.components


def _one_for_each_name(templates: Iterable[MetaTemplate]) -> dict[tuple[str, str], MetaTemplate]:
    """While Meta deletes a template, a new one with the same name can already exist."""
    best: dict[tuple[str, str], MetaTemplate] = {}
    for template in templates:
        key = (template.name, template.language)
        if key not in best or template.status == APPROVED:
            best[key] = template
    return best
