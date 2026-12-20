"""Retry a connection with backoff, for services that start or restart after the app."""

import asyncio
from collections.abc import Awaitable, Callable


async def connect_with_retry[T](
    connect: Callable[[], Awaitable[T]],
    *,
    attempts: int = 10,
    first_delay: float = 0.5,
    max_delay: float = 10.0,
    retry_on: tuple[type[Exception], ...] = (OSError,),
) -> T:
    """Call connect until it succeeds, doubling the wait after each failure.

    Args:
        connect: An async function that opens the connection.
        attempts: How many times to try before giving up.
        first_delay: Seconds to wait after the first failure.
        max_delay: The longest wait between tries.
        retry_on: Exception types that count as "not up yet".

    Returns:
        Whatever connect returns.

    Raises:
        ValueError: attempts is less than 1.

    """
    if attempts < 1:
        msg = "attempts must be at least 1"
        raise ValueError(msg)
    delay = first_delay
    for _ in range(attempts - 1):
        try:
            return await connect()
        except retry_on:
            await asyncio.sleep(delay)
            delay = min(delay * 2, max_delay)
    return await connect()
