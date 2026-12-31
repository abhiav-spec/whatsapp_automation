"""For uploads: save the consents of a file. The caller has locked the customers."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.consent.constants.consent_sources import ConsentSource
from modules.consent.repositories.add_consent_event_repository import add_events
from shared.constants.consent import ConsentAction, ConsentStatus
from shared.database.models.contact import Contact


@dataclass(frozen=True)
class FileConsent:
    contact: Contact
    source: ConsentSource
    given_at: datetime
    row_number: int


def _counts(consent: FileConsent) -> bool:
    contact = consent.contact
    if contact.consent_status is ConsentStatus.OPTED_OUT:
        return False  # a file never undoes a STOP
    # The same file again, or an older one, adds nothing new.
    return contact.consented_at is None or consent.given_at > contact.consented_at


async def save_file_consents(
    db: AsyncSession, user_id: UUID, import_id: UUID, consents: Sequence[FileConsent]
) -> None:
    await add_events(
        db,
        [
            {
                "contact_id": consent.contact.id,
                "action": ConsentAction.GRANTED,
                "source": consent.source.value,
                "proof_note": f"Row {consent.row_number} of the uploaded file",
                "user_id": user_id,
                "import_id": import_id,
                "occurred_at": consent.given_at,
            }
            for consent in consents
            if _counts(consent)
        ],
    )
