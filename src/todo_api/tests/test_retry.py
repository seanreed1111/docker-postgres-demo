"""Tests for connect_with_retry."""

import pytest

from todo_api.retry import connect_with_retry

pytestmark = pytest.mark.anyio


class FlakyConnection:
    """Fails a set number of times, then connects."""

    def __init__(self, failures: int) -> None:
        self.failures_left = failures
        self.calls = 0

    async def connect(self) -> str:
        self.calls += 1
        if self.failures_left > 0:
            self.failures_left -= 1
            msg = "connection refused"
            raise ConnectionRefusedError(msg)
        return "connected"


async def test_succeeds_when_the_service_comes_up_late() -> None:
    flaky = FlakyConnection(failures=2)
    result = await connect_with_retry(flaky.connect, first_delay=0)
    assert result == "connected"
    assert flaky.calls == 3


async def test_raises_when_every_attempt_fails() -> None:
    flaky = FlakyConnection(failures=5)
    with pytest.raises(ConnectionRefusedError, match="connection refused"):
        await connect_with_retry(flaky.connect, attempts=3, first_delay=0)
    assert flaky.calls == 3


async def test_does_not_retry_other_errors() -> None:
    calls = 0

    async def broken() -> str:
        nonlocal calls
        calls += 1
        msg = "bad password"
        raise PermissionError(msg)

    with pytest.raises(PermissionError):
        await connect_with_retry(broken, first_delay=0, retry_on=(ConnectionRefusedError,))
    assert calls == 1


async def test_rejects_zero_attempts() -> None:
    flaky = FlakyConnection(failures=0)
    with pytest.raises(ValueError, match="at least 1"):
        await connect_with_retry(flaky.connect, attempts=0)
