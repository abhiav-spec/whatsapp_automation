"""Move a status forward only. For the webhooks module, which opens the transaction."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.contacts.services.whatsapp_person_service import remember_user_id
from modules.messages.repositories.message_repository import contact_of, find_by_wamid
from modules.messages.services.save_result_service import act_on_failure, lock_with_contact
from shared.database.models.contact import Contact
from shared.database.models.message import Message, MessageStatus
from shared.whatsapp.payload_reader import StatusReport

STEPS = [MessageStatus.SENT, MessageStatus.DELIVERED, MessageStatus.READ]
BEFORE = [MessageStatus.SENDING, MessageStatus.UNKNOWN, MessageStatus.ACCEPTED]
ALREADY_SENT = "already_sent"


async def update_status(
    db: AsyncSession, phone_number_id: str, report: StatusReport
) -> tuple[bool, Contact | None]:
    """Return whether the message is ours, and its customer unless erased."""
    message_id = await _find(db, report)
    if message_id is None:
        return False, None
    contact, message = await lock_with_contact(db, message_id)
    if contact is not None:
        message.wamid = message.wamid or report.wamid
        await remember_user_id(db, contact, report.person.user_id)
    if report.status == MessageStatus.FAILED:
        # After "delivered" a failure makes no sense, and a second one changes nothing.
        if message.status in (*BEFORE, MessageStatus.SENT):
            message.status, message.failed_at = MessageStatus.FAILED, report.happened_at
            message.error_code = report.error_code
            await act_on_failure(db, phone_number_id, contact, message)
    elif report.status in STEPS:
        _move_forward(message, MessageStatus(report.status), report)
    return True, contact


async def _find(db: AsyncSession, report: StatusReport) -> UUID | None:
    """Our own ID works even if we never got an answer from Meta and do not know its ID."""
    if report.message_id and await contact_of(db, report.message_id):
        return report.message_id
    found = await find_by_wamid(db, report.wamid)
    return found[0] if found else None


def _move_forward(message: Message, status: MessageStatus, report: StatusReport) -> None:
    if message.status is MessageStatus.QUEUED:
        # Meta first refused it and sent it after all. It must not go out a second time.
        message.status, message.skip_reason = MessageStatus.SKIPPED, ALREADY_SENT
    order = [*BEFORE, *STEPS]
    if message.status in order and order.index(message.status) < order.index(status):
        message.status = status
    # A late "sent" still fills in its time. Meta can leave out "delivered" when it was read at once.
    if status is MessageStatus.SENT:
        message.sent_at = message.sent_at or report.happened_at
    else:
        message.delivered_at = message.delivered_at or report.happened_at
    if status is MessageStatus.READ:
        message.read_at = message.read_at or report.happened_at
