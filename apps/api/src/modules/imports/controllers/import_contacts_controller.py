"""POST /contacts/import"""

from fastapi import BackgroundTasks, Request

from modules.imports.dto.import_dto import ImportDto
from modules.imports.services.process_import_service import ImportJob, process_import
from modules.imports.services.start_import_service import start_import
from modules.imports.validations.uploaded_file import read_uploaded_file
from shared.database.session import Db
from shared.middleware.portal import AppSettings
from shared.middleware.rate_limit import client_ip
from shared.middleware.require_role import AnyUser


async def import_contacts_controller(
    request: Request, tasks: BackgroundTasks, user: AnyUser, settings: AppSettings, db: Db
) -> ImportDto:
    state = request.app.state
    state.rate_limiter.check(f"import:{user.id}", limit=10, seconds=600)
    data, file_name = await read_uploaded_file(request)
    import_file = await start_import(db, user, data, file_name)
    job = ImportJob(import_file.id, user.id, data, file_name, client_ip(request))
    tasks.add_task(process_import, state.session_factory, settings, job)
    return ImportDto.model_validate(import_file)
