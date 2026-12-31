"""Take tasks from a queue. A task is done only when its handler has finished."""

import asyncio
import logging
from collections.abc import Awaitable, Callable
from contextlib import suppress

from aio_pika.abc import AbstractIncomingMessage
from aio_pika.exceptions import AMQPError

from shared.queue.connection import QueueDown, TaskQueue

log = logging.getLogger("queue")

RECONNECT_AFTER = 5
PAUSE_AFTER_A_FAULT = 1


async def consume(
    tasks: TaskQueue, queue: str, handler: Callable[[str], Awaitable[None]], stop: asyncio.Event, at_once: int
) -> None:
    """Work until stop is set. Tasks that have started are finished first."""
    while not stop.is_set():
        try:
            await _consume_until_closed(tasks, queue, handler, stop, at_once)
        except QueueDown as error:
            log.error("RabbitMQ cannot be used: %s. Trying again.", error)
            await _wait(stop, RECONNECT_AFTER)


async def _consume_until_closed(tasks, queue, handler, stop, at_once) -> None:
    running: set[asyncio.Task] = set()

    async def on_task(message: AbstractIncomingMessage) -> None:
        task = asyncio.current_task()
        running.add(task)
        task.add_done_callback(running.discard)
        try:
            await handler(message.body.decode(errors="replace"))
        except Exception as error:  # any fault: RabbitMQ delivers it again, 5 times at most
            log.error("A task failed: %s", type(error).__name__)
            await _wait(stop, PAUSE_AFTER_A_FAULT)
            answer = message.reject(requeue=True)
        else:
            answer = message.ack()
        with suppress(AMQPError, OSError, RuntimeError):  # RabbitMQ is gone and will deliver it again
            await answer

    async with tasks.channel() as channel:
        await channel.set_qos(prefetch_count=at_once)
        source = await channel.get_queue(queue, ensure=False)
        tag = await source.consume(on_task)
        try:
            while not stop.is_set():
                if channel.is_closed:
                    raise ConnectionError
                await _wait(stop, 1)
            await source.cancel(tag)
        finally:
            await asyncio.gather(*running, return_exceptions=True)


async def _wait(stop: asyncio.Event, seconds: float) -> None:
    try:
        await asyncio.wait_for(stop.wait(), seconds)
    except TimeoutError:
        pass
