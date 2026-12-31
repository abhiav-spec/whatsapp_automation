"""Consumer: campaign messages. More than one copy may run.

Start it from apps/api:  python -m workers.sender
"""

import asyncio
import logging
import signal
import sys

from modules.messages.constants.message_constants import SENDERS_AT_ONCE
from modules.messages.events.message_task_handler import message_task_handler
from shared.config.settings import Settings, get_settings
from shared.database.engine import create_engine
from shared.database.session import create_session_factory
from shared.logger.logger import set_up_logging
from shared.queue.connection import TaskQueue
from shared.queue.consumer import consume
from shared.queue.topology import SEND
from shared.whatsapp.client import create_whatsapp_client

log = logging.getLogger("sender")


async def run(settings: Settings, stop: asyncio.Event) -> int:
    missing = settings.missing_whatsapp_settings + ([] if settings.rabbitmq_url else ["RABBITMQ_URL"])
    if missing:
        log.error("Fill in these settings first: %s", ", ".join(missing))
        return 1
    whatsapp = create_whatsapp_client(settings)
    engine = create_engine(settings.sqlalchemy_url)
    tasks = TaskQueue(settings.rabbitmq_url.get_secret_value())
    try:
        handler = message_task_handler(create_session_factory(engine), whatsapp, settings)
        log.info("Waiting for messages.")
        await consume(tasks, SEND, handler, stop, SENDERS_AT_ONCE)
    finally:
        await tasks.close()
        await whatsapp.close()
        await engine.dispose()
    return 0


async def main() -> int:
    set_up_logging()
    stop = asyncio.Event()
    for name in (signal.SIGINT, signal.SIGTERM):
        asyncio.get_running_loop().add_signal_handler(name, stop.set)
    return await run(get_settings(), stop)


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
