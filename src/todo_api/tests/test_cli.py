"""Tests for the command-line client, with a fake server behind it."""

import json

import httpx
import pytest

from todo_api.cli import main

NOTE = {"id": 7, "text": "buy milk", "created_at": "2026-12-20T12:00:00Z"}


def handler(request: httpx.Request) -> httpx.Response:
    """Answer like the real API does."""
    route = (request.method, request.url.path)
    if route in (("GET", "/health"), ("GET", "/health/db")):
        return httpx.Response(200, json={"status": "ok"})
    if route == ("POST", "/notes"):
        assert json.loads(request.content) == {"text": "buy milk"}
        return httpx.Response(201, json=NOTE)
    if route == ("GET", "/notes"):
        return httpx.Response(200, json=[NOTE])
    return httpx.Response(404)


FAKE = httpx.MockTransport(handler)


def test_health_prints_ok(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["health"], transport=FAKE) == 0
    assert capsys.readouterr().out == "ok\n"


def test_db_prints_ok(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["db"], transport=FAKE) == 0
    assert capsys.readouterr().out == "ok\n"


def test_add_posts_the_text_and_prints_the_id(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["add", "buy milk"], transport=FAKE) == 0
    assert capsys.readouterr().out == "added note 7\n"


def test_list_prints_one_tab_separated_line_per_note(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["list"], transport=FAKE) == 0
    assert capsys.readouterr().out == "7\t2026-12-20T12:00:00Z\tbuy milk\n"


def test_list_says_so_when_empty(capsys: pytest.CaptureFixture[str]) -> None:
    empty = httpx.MockTransport(lambda _request: httpx.Response(200, json=[]))
    assert main(["list"], transport=empty) == 0
    assert capsys.readouterr().out == "no notes yet\n"


def test_an_http_error_exits_1_and_names_the_status(capsys: pytest.CaptureFixture[str]) -> None:
    broken = httpx.MockTransport(lambda _request: httpx.Response(503))
    assert main(["db"], transport=broken) == 1
    assert "503" in capsys.readouterr().err


def test_an_unreachable_api_exits_1_with_a_clear_message(
    capsys: pytest.CaptureFixture[str],
) -> None:
    def refuse(request: httpx.Request) -> httpx.Response:
        msg = "connection refused"
        raise httpx.ConnectError(msg, request=request)

    assert (
        main(["--url", "http://nowhere.invalid", "health"], transport=httpx.MockTransport(refuse))
        == 1
    )
    err = capsys.readouterr().err
    assert "cannot reach http://nowhere.invalid" in err


def test_url_comes_from_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[str] = []

    def record(request: httpx.Request) -> httpx.Response:
        seen.append(str(request.url))
        return httpx.Response(200, json={"status": "ok"})

    monkeypatch.setenv("TODO_API_URL", "http://example.test:9000")
    assert main(["health"], transport=httpx.MockTransport(record)) == 0
    assert seen == ["http://example.test:9000/health"]
