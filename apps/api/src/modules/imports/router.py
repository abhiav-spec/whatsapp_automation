"""Addresses of this module."""

from fastapi import APIRouter, Response

from modules.imports.controllers.download_rejections_controller import download_rejections_controller
from modules.imports.controllers.get_import_controller import get_import_controller
from modules.imports.controllers.import_contacts_controller import import_contacts_controller
from modules.imports.validations.uploaded_file import FILE_IN_DOCS

router = APIRouter(tags=["imports"])

router.post("/contacts/import", status_code=202, openapi_extra=FILE_IN_DOCS)(import_contacts_controller)
router.get("/imports/{import_id}")(get_import_controller)
router.get(
    "/imports/{import_id}/rejections",
    response_class=Response,
    responses={200: {"content": {"text/csv": {}}}},
)(download_rejections_controller)
