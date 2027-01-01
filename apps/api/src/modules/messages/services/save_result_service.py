"""Save what happened to one message. The caller opens the transaction."""

from datetime import timedelta
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.campaigns.services.sending_campaign_service import get_sending_campaign, pause_for_problem
from modules.consent.services.record_whatsapp_opt_out_service import record_whatsapp_opt_out
from modules.contacts.services.audience_service import lock_for_message
from modules.messages.constants.message_constants import (
    NO_CONNECTION_WAIT,
    TEMPLATE_PROBLEM,
    UNKNOWN_ERROR,
    WAIT_BEFORE_RETRY,
)
from modules.messages.repositories.message_repository import contact_of, lock_message
from modules.whatsapp_account.services.emergency_pause_service import pause_all_sending
from shared.database.models.contact import Contact
from shared.database.models.message import Message, MessageStatus
from shared.utils.time_util import now
from shared.whatsapp.error_codes import RETRIES, SendProblem, pause_reason, send_problem


async def lock_with_contact(db: AsyncSession, message_id: UUID) -> tuple[Contact | None, Message]:
    """The customer first, then the message, as everywhere else. No contact means it was erased."""
    contact = await lock_for_message(db, await contact_of(db, message_id))
    return contact, await lock_message(db, message_id)


async def save_accepted(db: AsyncSession, message_id: UUID, wamid: str) -> None:
    contact, message = await lock_with_contact(db, message_id)
    if contact is not None:
        message.wamid = wamid  # it can contain the phone number, so not after an erase
    if message.status in (MessageStatus.SENDING, MessageStatus.UNKNOWN):
        message.status = MessageStatus.ACCEPTED
    message.accepted_at = now()


async def save_unclear(db: AsyncSession, message_id: UUID, *, was_sent_perhaps: bool) -> None:
    _, message = await lock_with_contact(db, message_id)
    if message.status is not MessageStatus.SENDING:
        return
    if was_sent_perhaps:
        message.status = MessageStatus.UNKNOWN
    else:
        _queue_again(message, NO_CONNECTION_WAIT)


async def save_refused(db: AsyncSession, phone_number_id: str, message_id: UUID, code: int | None) -> None:
    contact, message = await lock_with_contact(db, message_id)
    if message.status is not MessageStatus.SENDING:
        return
    message.error_code = code
    problem = send_problem(code)
    if problem is SendProblem.STOP_ALL:
        _queue_again(message)
        await db.flush()
        await pause_all_sending(db, phone_number_id, pause_reason(code))
    elif problem is SendProblem.TRY_LATER and message.attempts < RETRIES[code]:
        minutes = WAIT_BEFORE_RETRY[min(message.attempts, len(WAIT_BEFORE_RETRY)) - 1]
        _queue_again(message, timedelta(minutes=minutes))
    elif problem is SendProblem.PAUSE_CAMPAIGN and not message.is_test:
        _queue_again(message)
        await _pause_campaign(db, message, TEMPLATE_PROBLEM)
    else:
        message.status, message.failed_at = MessageStatus.FAILED, now()
        await act_on_failure(db, phone_number_id, contact, message)


async def act_on_failure(
    db: AsyncSession, phone_number_id: str, contact: Contact | None, message: Message
) -> None:
    """The message has failed. Does that matter for the customer, the campaign or all sending?"""
    await db.flush()
    code = message.error_code
    problem = send_problem(code)
    if problem is SendProblem.STOP_ALL:
        await pause_all_sending(db, phone_number_id, pause_reason(code))
    elif problem is SendProblem.OPTED_OUT and contact is not None:
        await record_whatsapp_opt_out(db, contact)
    elif problem is SendProblem.PAUSE_CAMPAIGN and not message.is_test:
        await _pause_campaign(db, message, TEMPLATE_PROBLEM)
    elif problem is SendProblem.NOT_KNOWN and not message.is_test:
        # Every other message could fail in the same way, so a person must look first.
        await _pause_campaign(db, message, UNKNOWN_ERROR)


def _queue_again(message: Message, wait: timedelta = timedelta(0)) -> None:
    """Only after Meta clearly did not take the message."""
    message.status, message.published_at = MessageStatus.QUEUED, None
    message.next_attempt_at = now() + wait


async def _pause_campaign(db: AsyncSession, message: Message, reason: str) -> None:
    await db.flush()
    await pause_for_problem(db, await get_sending_campaign(db, message.campaign_id, lock=True), reason)
