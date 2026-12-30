"""How and when the customer agreed again, and why the STOP is undone."""

from modules.consent.validations.consent_event_input import ConsentEventInput
from shared.utils.text_types import Note


class ReverseOptOutInput(ConsentEventInput):
    proof_note: Note  # the reason, always needed
