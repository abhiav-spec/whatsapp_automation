"""Addresses of this module. AnyUser is an admin or staff, AdminUser only an admin."""

from fastapi import APIRouter, Response

from modules.contacts.controllers.create_contact_controller import create_contact_controller
from modules.contacts.controllers.erase_contact_controller import erase_contact_controller
from modules.contacts.controllers.export_contacts_controller import export_contacts_controller
from modules.contacts.controllers.get_contact_controller import get_contact_controller
from modules.contacts.controllers.list_contacts_controller import list_contacts_controller
from modules.contacts.controllers.update_contact_controller import update_contact_controller

router = APIRouter(prefix="/contacts", tags=["contacts"])

router.post("", status_code=201)(create_contact_controller)
router.get("")(list_contacts_controller)
# Before /{contact_id}, or "export" would be read as an ID.
router.get("/export", response_class=Response, responses={200: {"content": {"text/csv": {}}}})(
    export_contacts_controller
)
router.get("/{contact_id}")(get_contact_controller)
router.patch("/{contact_id}")(update_contact_controller)
router.delete("/{contact_id}", status_code=204)(erase_contact_controller)
