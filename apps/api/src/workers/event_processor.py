"""Consumer: statuses, replies and our automatic answers. More than one copy may run.

Start it from apps/api:  python -m workers.event_processor
"""

import asyncio
import logging
import signal
import sys

from modules.webhooks.constants.webhook_constants import EVENTS_AT_ONCE
from modules.webhooks.events.webhook_task_handler import webhook_task_handler
from shared.config.settings import Settings, get_settings
from shared.database.engine import create_engine
from shared.database.session import create_session_factory
from shared.logger.logger import set_up_logging
from shared.queue.connection import TaskQueue
from shared.queue.consumer import consume
from shared.queue.topology import EVENTS
from shared.whatsapp.client import create_whatsapp_client

log = logging.getLogger("events")


async def run(settings: Settings, stop: asyncio.Event) -> int:
    missing = settings.missing_whatsapp_settings + ([] if settings.rabbitmq_url else ["RABBITMQ_URL"])
    if missing:
        log.error("Fill in these settings first: %s", ", ".join(missing))
        return 1
    whatsapp = create_whatsapp_client(settings)
    engine = create_engine(settings.sqlalchemy_url)
    tasks = TaskQueue(settings.rabbitmq_url.get_secret_value())
    try:
        handler = webhook_task_handler(create_session_factory(engine), whatsapp, settings)
        log.info("Waiting for news from Meta.")
        await consume(tasks, EVENTS, handler, stop, EVENTS_AT_ONCE)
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
