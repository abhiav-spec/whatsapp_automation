"""One connection to RabbitMQ. It opens when it is needed, and again after a fault."""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import aio_pika
from aio_pika.abc import AbstractChannel, AbstractConnection
from aio_pika.exceptions import AMQPError

from shared.queue.topology import declare_queues

TIMEOUT = 10


class QueueDown(Exception):
    """RabbitMQ cannot be used now. The work is safe in PostgreSQL."""


class TaskQueue:
    def __init__(self, url: str) -> None:
        self._url = url
        self._connection: AbstractConnection | None = None
        self._channel: AbstractChannel | None = None
        self._opening = asyncio.Lock()

    @asynccontextmanager
    async def channel(self) -> AsyncIterator[AbstractChannel]:
        try:
            async with asyncio.timeout(TIMEOUT):
                channel = await self._open()
            yield channel
        except (AMQPError, OSError, TimeoutError, RuntimeError) as error:
            await self.close()
            # "from None", because the original error can hold the address with the password.
            raise QueueDown(type(error).__name__) from None
        except Exception:
            await self.close()  # tasks that were taken but not finished go back to the queue
            raise

    async def publish(self, queue: str, task: str) -> None:
        """Returns only after RabbitMQ has confirmed that the task is saved."""
        message = aio_pika.Message(task.encode(), delivery_mode=aio_pika.DeliveryMode.PERSISTENT)
        async with self.channel() as channel:
            await channel.default_exchange.publish(message, routing_key=queue, timeout=TIMEOUT)

    async def close(self) -> None:
        connection, self._connection, self._channel = self._connection, None, None
        if connection:
            try:
                await connection.close()
            except (AMQPError, OSError, RuntimeError):
                pass  # it was already broken

    async def _open(self) -> AbstractChannel:
        async with self._opening:
            if self._channel is None or self._channel.is_closed:
                self._connection = await aio_pika.connect(self._url)
                self._channel = await self._connection.channel()
                await declare_queues(self._channel)
            return self._channel
