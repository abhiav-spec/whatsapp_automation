"""Read the file and save the customers. Runs after the answer was sent."""

import asyncio
import logging
from dataclasses import asdict, dataclass
from uuid import UUID

from sqlalchemy import func
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from modules.audit_logs.constants.audit_actions import AuditAction
from modules.audit_logs.services.write_audit_log_service import write_audit_log
from modules.consent.services.save_file_consents_service import FileConsent, save_file_consents
from modules.contacts.services.save_many_contacts_service import NewContact, save_many_contacts
from modules.imports.constants.import_constants import KEEP_REJECTIONS
from modules.imports.repositories.imports_repository import (
    lock_running_import,
    mark_failed,
    wait_for_other_imports,
)
from modules.imports.repositories.rejections_repository import add_rejections, delete_rejections_older_than
from modules.imports.utils.file_reader_util import FileProblem, read_rows
from modules.imports.utils.row_check_util import CheckedFile, check_rows
from modules.tags.services.get_or_create_tags_service import get_or_create_tags
from shared.config.settings import Settings
from shared.database.models.import_file import ImportFile, ImportStatus

log = logging.getLogger("imports")

TRY_AGAIN = "Something went wrong and nothing was saved. Please upload the file again."


@dataclass(frozen=True)
class ImportJob:
    import_id: UUID
    user_id: UUID
    data: bytes
    file_name: str
    ip_address: str | None


async def process_import(
    sessions: async_sessionmaker[AsyncSession], settings: Settings, job: ImportJob
) -> None:
    try:
        async with sessions() as db, db.begin():  # one transaction: all rows are saved, or none
            import_file = await lock_running_import(db, job.import_id)
            if import_file is None:
                return
            checked = await asyncio.to_thread(lambda: check_rows(read_rows(job.data, job.file_name)))
            await _save(db, settings, job, import_file, checked)
    except FileProblem as problem:
        await _fail(sessions, job.import_id, problem.message)
    except Exception as error:
        log.error("Import %s failed: %s", job.import_id, type(error).__name__)
        await _fail(sessions, job.import_id, TRY_AGAIN)


async def _fail(sessions: async_sessionmaker[AsyncSession], import_id: UUID, message: str) -> None:
    async with sessions() as db, db.begin():
        await mark_failed(db, import_id, message)


async def _save(
    db: AsyncSession, settings: Settings, job: ImportJob, import_file: ImportFile, checked: CheckedFile
) -> None:
    await wait_for_other_imports(db)
    await delete_rejections_older_than(db, KEEP_REJECTIONS)
    people = checked.people.values()
    tag_names: dict[str, str] = {}
    for person in people:
        tag_names = {**person.tags, **tag_names}  # the first spelling in the file wins
    tag_ids = await get_or_create_tags(db, job.user_id, list(tag_names.values()), job.ip_address)
    saved = await save_many_contacts(
        db,
        settings,
        job.user_id,
        [NewContact(p.phone, p.name, {tag_ids[tag_names[key]] for key in p.tags}) for p in people],
    )
    consents = [
        FileConsent(saved.contacts[p.phone], p.consent.source, p.consent.given_at, p.consent.row_number)
        for p in people
        if p.consent
    ]
    await save_file_consents(db, job.user_id, job.import_id, consents)
    await add_rejections(db, [{"import_id": job.import_id, **asdict(row)} for row in checked.rejections])

    import_file.status = ImportStatus.COMPLETED
    import_file.total_rows = checked.good_rows + len(checked.rejections)
    import_file.added_rows = saved.added
    import_file.merged_rows = checked.good_rows - saved.added
    import_file.rejected_rows = len(checked.rejections)
    import_file.completed_at = func.clock_timestamp()
    write_audit_log(
        db,
        AuditAction.CONTACTS_IMPORTED,
        user_id=job.user_id,
        record_type="import",
        record_id=job.import_id,
        ip_address=job.ip_address,
        details={
            "added": import_file.added_rows,
            "merged": import_file.merged_rows,
            "rejected": import_file.rejected_rows,
        },
    )
