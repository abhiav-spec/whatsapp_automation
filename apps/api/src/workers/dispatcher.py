"""Producer: runs the jobs. Sending joins it with the messages module.

Start it from apps/api:  python -m workers.dispatcher
"""

import asyncio
import logging
import signal
import sys
from datetime import timedelta

from sqlalchemy.exc import SQLAlchemyError

from modules.campaigns.jobs.complete_campaigns_job import complete_campaigns_job
from modules.campaigns.jobs.start_scheduled_campaigns_job import start_scheduled_campaigns_job
from modules.templates.jobs.sync_templates_job import sync_templates_job
from modules.whatsapp_account.jobs.refresh_account_job import refresh_account_job
from shared.config.settings import Settings, get_settings
from shared.database.engine import create_engine
from shared.database.session import create_session_factory
from shared.logger.logger import set_up_logging
from shared.whatsapp.client import create_whatsapp_client

log = logging.getLogger("dispatcher")

JOBS = (
    refresh_account_job,
    sync_templates_job,
    start_scheduled_campaigns_job,
    complete_campaigns_job,
)


AFTER_A_FAULT = timedelta(minutes=1)


async def repeat(job, stop: asyncio.Event, *args) -> None:
    """Run the job, wait as long as it says, and run it again."""
    while not stop.is_set():
        try:
            wait = await job(*args)
        except SQLAlchemyError as error:
            log.error("%s failed: %s", job.__name__, type(error).__name__)
            wait = AFTER_A_FAULT
        # The jobs that run every minute would fill the log.
        log.log(
            logging.INFO if wait > AFTER_A_FAULT else logging.DEBUG,
            "%s is done. Next run in %d minutes.",
            job.__name__,
            wait.total_seconds() // 60,
        )
        try:
            await asyncio.wait_for(stop.wait(), wait.total_seconds())
        except TimeoutError:
            pass


async def run(settings: Settings, stop: asyncio.Event) -> int:
    whatsapp = create_whatsapp_client(settings)
    if whatsapp is None:
        log.error("Fill in these settings first: %s", ", ".join(settings.missing_whatsapp_settings))
        return 1
    engine = create_engine(settings.sqlalchemy_url)
    try:
        session_factory = create_session_factory(engine)
        async with asyncio.TaskGroup() as group:  # if one job breaks, the program ends and is restarted
            for job in JOBS:
                group.create_task(repeat(job, stop, session_factory, whatsapp))
    finally:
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
