"""Tests for the command-line client, with a fake server behind it."""

import json

import httpx2
import pytest

from todo_api.cli import main

NOTE = {"id": 7, "text": "buy milk", "created_at": "2026-12-20T12:00:00Z"}


def handler(request: httpx2.Request) -> httpx2.Response:
    """Answer like the real API does."""
    route = (request.method, request.url.path)
    if route in (("GET", "/health"), ("GET", "/health/db")):
        return httpx2.Response(200, json={"status": "ok"})
    if route == ("POST", "/notes"):
        assert json.loads(request.content) == {"text": "buy milk"}
        return httpx2.Response(201, json=NOTE)
    if route == ("GET", "/notes"):
        return httpx2.Response(200, json=[NOTE])
    return httpx2.Response(404)


FAKE = httpx2.MockTransport(handler)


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
    empty = httpx2.MockTransport(lambda _request: httpx2.Response(200, json=[]))
    assert main(["list"], transport=empty) == 0
    assert capsys.readouterr().out == "no notes yet\n"


def test_an_http_error_exits_1_and_names_the_status(capsys: pytest.CaptureFixture[str]) -> None:
    broken = httpx2.MockTransport(lambda _request: httpx2.Response(503))
    assert main(["db"], transport=broken) == 1
    assert "503" in capsys.readouterr().err


def test_an_unreachable_api_exits_1_with_a_clear_message(
    capsys: pytest.CaptureFixture[str],
) -> None:
    def refuse(request: httpx2.Request) -> httpx2.Response:
        msg = "connection refused"
        raise httpx2.ConnectError(msg, request=request)

    assert (
        main(["--url", "http://nowhere.invalid", "health"], transport=httpx2.MockTransport(refuse))
        == 1
    )
    err = capsys.readouterr().err
    assert "cannot reach http://nowhere.invalid" in err


def test_url_comes_from_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[str] = []

    def record(request: httpx2.Request) -> httpx2.Response:
        seen.append(str(request.url))
        return httpx2.Response(200, json={"status": "ok"})

    monkeypatch.setenv("TODO_API_URL", "http://example.test:9000")
    assert main(["health"], transport=httpx2.MockTransport(record)) == 0
    assert seen == ["http://example.test:9000/health"]
