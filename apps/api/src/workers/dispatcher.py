"""Producer: runs the jobs. Run only one copy, because it controls the sending speed.

Start it from apps/api:  python -m workers.dispatcher
"""

import asyncio
import logging
import signal
import sys
from datetime import timedelta

from sqlalchemy.exc import SQLAlchemyError

from modules.auto_replies.jobs.mark_stuck_replies_job import mark_stuck_replies_job
from modules.campaigns.jobs.complete_campaigns_job import complete_campaigns_job
from modules.campaigns.jobs.start_scheduled_campaigns_job import start_scheduled_campaigns_job
from modules.messages.jobs.mark_stuck_messages_job import mark_stuck_messages_job
from modules.messages.jobs.publish_messages_job import publish_messages_job
from modules.messages.jobs.report_failed_tasks_job import report_failed_tasks_job
from modules.messages.jobs.report_unknown_messages_job import report_unknown_messages_job
from modules.templates.jobs.sync_templates_job import sync_templates_job
from modules.webhooks.jobs.delete_old_events_job import delete_old_events_job
from modules.webhooks.jobs.publish_events_job import publish_events_job
from modules.webhooks.jobs.report_silence_job import report_silence_job
from modules.whatsapp_account.jobs.refresh_account_job import refresh_account_job
from shared.config.settings import Settings, get_settings
from shared.database.engine import create_engine
from shared.database.session import create_session_factory
from shared.logger.logger import set_up_logging
from shared.queue.connection import QueueDown, TaskQueue
from shared.whatsapp.client import create_whatsapp_client

log = logging.getLogger("dispatcher")

JOBS = (
    refresh_account_job,
    sync_templates_job,
    start_scheduled_campaigns_job,
    complete_campaigns_job,
    mark_stuck_messages_job,
    mark_stuck_replies_job,
    report_unknown_messages_job,
    report_silence_job,
    delete_old_events_job,
)
QUEUE_JOBS = (publish_messages_job, publish_events_job, report_failed_tasks_job)  # these need RabbitMQ


AFTER_A_FAULT = timedelta(minutes=1)
QUEUE_DOWN_WAIT = timedelta(seconds=10)


async def repeat(job, stop: asyncio.Event, *args) -> None:
    """Run the job, wait as long as it says, and run it again."""
    while not stop.is_set():
        try:
            wait = await job(*args)
        except SQLAlchemyError as error:
            log.error("%s failed: %s", job.__name__, type(error).__name__)
            wait = AFTER_A_FAULT
        except QueueDown as error:
            log.error("%s: RabbitMQ cannot be used: %s", job.__name__, error)
            wait = QUEUE_DOWN_WAIT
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
    tasks = TaskQueue(settings.rabbitmq_url.get_secret_value()) if settings.rabbitmq_url else None
    if tasks is None:
        log.warning("Nothing will be sent, because RABBITMQ_URL is empty. The other jobs run.")
    try:
        session_factory = create_session_factory(engine)
        async with asyncio.TaskGroup() as group:  # if one job breaks, the program ends and is restarted
            for job in JOBS:
                group.create_task(repeat(job, stop, session_factory, whatsapp))
            for job in QUEUE_JOBS if tasks else ():
                group.create_task(repeat(job, stop, session_factory, tasks, whatsapp.phone_number_id))
    finally:
        if tasks:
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
