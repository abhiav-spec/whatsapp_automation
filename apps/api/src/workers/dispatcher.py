"""Producer: runs the jobs. Campaign sending joins it with the campaigns module.

Start it from apps/api:  python -m workers.dispatcher
"""

import asyncio
import logging
import signal
import sys

from modules.whatsapp_account.jobs.refresh_account_job import refresh_account_job
from shared.config.settings import Settings, get_settings
from shared.database.engine import create_engine
from shared.database.session import create_session_factory
from shared.logger.logger import set_up_logging
from shared.whatsapp.client import create_whatsapp_client

log = logging.getLogger("dispatcher")


async def run(settings: Settings, stop: asyncio.Event) -> int:
    whatsapp = create_whatsapp_client(settings)
    if whatsapp is None:
        log.error("Fill in these settings first: %s", ", ".join(settings.missing_whatsapp_settings))
        return 1
    engine = create_engine(settings.sqlalchemy_url)
    try:
        while not stop.is_set():
            wait = await refresh_account_job(create_session_factory(engine), whatsapp)
            log.info("WhatsApp account checked. Next check in %d minutes.", wait.total_seconds() // 60)
            try:
                await asyncio.wait_for(stop.wait(), wait.total_seconds())
            except TimeoutError:
                pass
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
