"""Queue names and settings."""

from aio_pika.abc import AbstractChannel, AbstractQueue

SEND = "messages.send"
EVENTS = "webhooks.process"
FAILED = "tasks.failed"

MAX_DELIVERIES = 5

# Quorum queues are saved on disk, so tasks survive a restart.
_WORK = {
    "x-queue-type": "quorum",
    "x-delivery-limit": MAX_DELIVERIES,
    "x-dead-letter-exchange": "",
    "x-dead-letter-routing-key": FAILED,
}
_SETTINGS = {
    SEND: _WORK,
    EVENTS: _WORK,
    FAILED: {"x-queue-type": "quorum"},
}


async def declare_queues(channel: AbstractChannel) -> dict[str, AbstractQueue]:
    return {
        name: await channel.declare_queue(name, durable=True, arguments=settings)
        for name, settings in _SETTINGS.items()
    }
