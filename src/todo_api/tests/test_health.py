"""Tests for the routes that need no database."""

from fastapi.testclient import TestClient

from todo_api.main import create_app
from todo_api.settings import Settings


def test_health_says_ok_without_a_database() -> None:
    # No `with`: the lifespan, which opens the pool, is not started.
    client = TestClient(create_app(Settings()))
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_api_docs_are_off_by_default() -> None:
    client = TestClient(create_app(Settings()))
    assert client.get("/docs").status_code == 404
