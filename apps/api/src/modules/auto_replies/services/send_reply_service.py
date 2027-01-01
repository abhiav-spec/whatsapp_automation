"""Send a saved reply. It is tried again only when Meta surely did not take it."""

import asyncio
import logging

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from modules.auto_replies.constants.auto_reply_constants import WAIT_BEFORE_RETRY
from modules.auto_replies.services.reply_to_customer_service import Reply
from modules.auto_replies.services.save_reply_result_service import (
    save_reply_accepted,
    save_reply_failed,
    save_reply_unclear,
)
from shared.whatsapp.client import NoAnswer, NotSent, Refused, WhatsAppClient
from shared.whatsapp.error_codes import SendProblem, send_problem

log = logging.getLogger("events")


async def send_reply(
    session_factory: async_sessionmaker[AsyncSession], whatsapp: WhatsAppClient, reply: Reply
) -> None:
    for wait in (*WAIT_BEFORE_RETRY, None):
        code = None
        try:
            wamid = await whatsapp.send(reply.payload)
        except Refused as error:
            code = error.code
            may_try_again = send_problem(code) is SendProblem.TRY_LATER
        except NotSent:
            may_try_again = True
        except NoAnswer as error:
            log.warning("The reply to %s has no clear result: %s", reply.id, error)
            async with session_factory() as db, db.begin():
                await save_reply_unclear(db, reply.id)
            return
        else:
            async with session_factory() as db, db.begin():
                await save_reply_accepted(db, reply.id, wamid)
            return
        if wait is None or not may_try_again:
            break
        await asyncio.sleep(wait)
    log.warning("The reply to %s was not sent. Meta error: %s", reply.id, code)
    async with session_factory() as db, db.begin():
        await save_reply_failed(db, whatsapp.phone_number_id, reply.id, code)
