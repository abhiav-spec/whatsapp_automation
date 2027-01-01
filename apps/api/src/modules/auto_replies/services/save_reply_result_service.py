"""Save what happened to one reply. The caller opens the transaction.

Meta's news can come before its answer, so a result never replaces a better one.
"""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.auto_replies.repositories.replies_repository import contact_of_reply, find_reply, lock_reply
from modules.contacts.services.audience_service import lock_for_message
from modules.follow_ups.constants.follow_up_reasons import FollowUpReason
from modules.follow_ups.services.open_follow_up_service import open_follow_up
from modules.whatsapp_account.services.emergency_pause_service import pause_all_sending
from shared.constants.consent import ConsentStatus
from shared.database.models.contact import Contact
from shared.database.models.inbound_message import InboundMessage, ReplyStatus
from shared.utils.time_util import now
from shared.whatsapp.error_codes import pause_reason
from shared.whatsapp.payload_reader import StatusReport

NOT_CLEAR = (ReplyStatus.SENDING, ReplyStatus.UNKNOWN)
REACHED_META = {"sent", "delivered", "read"}


async def save_reply_accepted(db: AsyncSession, reply_id: UUID, wamid: str) -> None:
    contact, message = await _lock(db, reply_id)
    _accept(message, contact, wamid)


async def save_reply_unclear(db: AsyncSession, reply_id: UUID) -> None:
    _, message = await _lock(db, reply_id)
    if message.reply_status is ReplyStatus.SENDING:
        message.reply_status = ReplyStatus.UNKNOWN


async def save_reply_failed(db: AsyncSession, phone_number_id: str, reply_id: UUID, code: int | None) -> None:
    contact, message = await _lock(db, reply_id)
    if message.reply_status in NOT_CLEAR:
        await _fail(db, phone_number_id, contact, message, code)


async def update_reply_status(
    db: AsyncSession, phone_number_id: str, report: StatusReport
) -> tuple[bool, Contact | None]:
    """For the webhooks module. Return whether this is about a reply, and its customer unless erased."""
    found = await find_reply(db, report.message_id, report.wamid)
    if found is None:
        return False, None
    contact, message = await _lock(db, found[0])
    if report.status in REACHED_META:
        _accept(message, contact, report.wamid)
    elif report.status == "failed" and message.reply_status in (*NOT_CLEAR, ReplyStatus.ACCEPTED):
        await _fail(db, phone_number_id, contact, message, report.error_code)
    return True, contact


async def _lock(db: AsyncSession, reply_id: UUID) -> tuple[Contact | None, InboundMessage]:
    """The customer first, as everywhere else. None if erased, or not in our list."""
    contact_id = await contact_of_reply(db, reply_id)
    contact = await lock_for_message(db, contact_id) if contact_id else None
    return contact, await lock_reply(db, reply_id)


def _accept(message: InboundMessage, contact: Contact | None, wamid: str) -> None:
    was_erased = message.contact_id is not None and contact is None
    if not was_erased:
        message.reply_wamid = message.reply_wamid or wamid  # it can contain the phone number
    if message.reply_status in NOT_CLEAR:
        message.reply_status, message.replied_at = ReplyStatus.ACCEPTED, now()


async def _fail(
    db: AsyncSession,
    phone_number_id: str,
    contact: Contact | None,
    message: InboundMessage,
    code: int | None,
) -> None:
    message.reply_status, message.reply_error_code = ReplyStatus.FAILED, code
    await db.flush()
    # After a STOP nobody needs to call. Everybody else still waits for an answer.
    if contact is not None and contact.consent_status is not ConsentStatus.OPTED_OUT:
        reason = FollowUpReason.REPLY_FAILED
        await open_follow_up(db, contact.id, message.id, message.reply_to_message, reason)
    if reason := pause_reason(code):
        await pause_all_sending(db, phone_number_id, reason)
