"""Addresses of this module. They are under /contacts because consent belongs to one customer."""

from fastapi import APIRouter

from modules.consent.controllers.record_consent_controller import record_consent_controller
from modules.consent.controllers.record_opt_out_controller import record_opt_out_controller
from modules.consent.controllers.reverse_opt_out_controller import reverse_opt_out_controller

router = APIRouter(prefix="/contacts/{contact_id}", tags=["consent"])

router.post("/consent")(record_consent_controller)
router.post("/opt-out")(record_opt_out_controller)
router.post("/reverse-opt-out")(reverse_opt_out_controller)
