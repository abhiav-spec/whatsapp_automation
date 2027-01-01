"""Decide about one message: STOP, open follow-up, person, keyword, menu.

The caller opens the transaction and has locked the customer. The reply is only saved here. It is sent
after the transaction, because Meta cannot take a message back if saving fails.
"""

from dataclasses import dataclass
from datetime import timedelta
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.alerts.services.raise_alert_service import raise_alert
from modules.auto_replies.constants.auto_reply_constants import (
    ANSWERED_KINDS,
    MAX_REPLIES_PER_HOUR,
    MENU_ONCE_IN,
    REPLY_WITHIN,
)
from modules.auto_replies.repositories.replies_repository import (
    count_replies,
    last_action,
    wait_for_my_turn,
)
from modules.auto_replies.services.match_keyword_service import Wish
from modules.contacts.services.whatsapp_person_service import add_person, mark_interested
from modules.follow_ups.constants.follow_up_reasons import FollowUpReason
from modules.follow_ups.services.open_follow_up_service import (
    has_open_follow_up,
    last_closed_at,
    open_follow_up,
)
from modules.whatsapp_account.services.get_daily_limit_service import is_sending_paused
from shared.config.settings import Settings
from shared.constants.consent import ConsentStatus
from shared.database.models.auto_reply import AutoReplyRule, RuleAction
from shared.database.models.contact import Contact
from shared.database.models.inbound_message import InboundMessage, ReplyStatus
from shared.utils.time_util import now
from shared.whatsapp.payload_builder import text_message
from shared.whatsapp.payload_reader import Person

ALERT = "Somebody asked for a call, but is not in the customer list and has no visible phone number."


@dataclass(frozen=True)
class Reply:
    id: UUID  # of the customer's message
    payload: dict[str, Any]


async def confirm_stop(
    db: AsyncSession, settings: Settings, message: InboundMessage, contact: Contact | None, wish: Wish
) -> Reply | None:
    """Only after the first STOP. The limit does not count, because this can happen only once."""
    rule = wish.rule or wish.first(RuleAction.OPT_OUT)
    if rule is None or _is_late(message):
        return None
    return await _save_reply(db, settings, message, contact, rule)


async def reply_to_customer(
    db: AsyncSession, settings: Settings, message: InboundMessage, contact: Contact | None, wish: Wish
) -> Reply | None:
    if message.message_type not in ANSWERED_KINDS:
        return None
    if contact is None:
        await wait_for_my_turn(db, message.from_phone or message.from_user_id or "")
    elif await has_open_follow_up(db, contact.id):
        return None  # a person takes care of this customer

    has_stopped = contact is not None and contact.consent_status is ConsentStatus.OPTED_OUT
    if wish.may_be_stop:
        if not has_stopped:
            await _ask_staff(db, message, contact, FollowUpReason.MAY_BE_STOP)
        return None
    rule = wish.rule
    if rule is None:
        if wish.is_small_talk or has_stopped:
            return None
        rule = await _menu(db, message, contact, wish)
        if rule is None:
            await _ask_staff(db, message, contact, FollowUpReason.NO_MATCH)
            return None

    message.rule_id = rule.id
    if rule.action is RuleAction.HANDOVER:
        contact = contact or await _add_customer(db, settings, message)
        await _ask_staff(db, message, contact, FollowUpReason.ASKED_FOR_PERSON)
    elif rule.action is RuleAction.REPLY_INTERESTED and contact is not None:
        mark_interested(contact, message.received_at)
    if _is_late(message):
        await _ask_staff(db, message, contact, FollowUpReason.TOO_LATE)
        return None
    if await count_replies(db, message, now() - timedelta(hours=1)) >= MAX_REPLIES_PER_HOUR:
        await _ask_staff(db, message, contact, FollowUpReason.TOO_MANY_MESSAGES)
        return None
    return await _save_reply(db, settings, message, contact, rule)


async def _menu(
    db: AsyncSession, message: InboundMessage, contact: Contact | None, wish: Wish
) -> AutoReplyRule | None:
    """None if there is no menu, or the last message led to it already. A closed follow-up starts again."""
    since = now() - MENU_ONCE_IN
    if contact and (closed := await last_closed_at(db, contact.id)):
        since = max(since, closed)
    if await last_action(db, message, since) is RuleAction.MENU:
        return None
    return wish.first(RuleAction.MENU)


async def _ask_staff(
    db: AsyncSession, message: InboundMessage, contact: Contact | None, reason: FollowUpReason
) -> None:
    """Somebody who is not in our list gets a follow-up only after asking for a person."""
    if contact is not None:
        await open_follow_up(db, contact.id, message.id, message.reply_to_message, reason)


async def _add_customer(db: AsyncSession, settings: Settings, message: InboundMessage) -> Contact | None:
    """Without consent, so this customer gets no campaigns."""
    person = Person(message.from_phone, message.from_user_id)
    contact = await add_person(db, person, settings.phone_hash_secret.get_secret_value())
    if contact is None:
        await raise_alert(db, "call_without_number", ALERT)
    else:
        message.contact_id = contact.id
    return contact


async def _save_reply(
    db: AsyncSession,
    settings: Settings,
    message: InboundMessage,
    contact: Contact | None,
    rule: AutoReplyRule,
) -> Reply | None:
    message.rule_id, message.reply_text = rule.id, rule.reply_text
    phone = contact.phone if contact else message.from_phone
    if await is_sending_paused(db, settings.whatsapp_phone_number_id) or not (phone or message.from_user_id):
        message.reply_status = ReplyStatus.FAILED
        if rule.action is not RuleAction.OPT_OUT:
            await _ask_staff(db, message, contact, FollowUpReason.REPLY_FAILED)
        return None
    message.reply_status = ReplyStatus.SENDING
    return Reply(message.id, text_message(message.id, phone, message.from_user_id, rule.reply_text))


def _is_late(message: InboundMessage) -> bool:
    return message.received_at < now() - REPLY_WITHIN
