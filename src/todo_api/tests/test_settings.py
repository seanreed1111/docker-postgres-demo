"""Tests for settings and secret reading."""

from pathlib import Path

import pytest

from todo_api.settings import CliSettings, Settings, read_secret


def test_read_secret_strips_the_trailing_newline(tmp_path: Path) -> None:
    secret_file = tmp_path / "db_password"
    secret_file.write_text("FAKEFAKEFAKE-test-password\n", encoding="utf-8")
    assert read_secret(secret_file).get_secret_value() == "FAKEFAKEFAKE-test-password"


def test_read_secret_does_not_leak_through_repr(tmp_path: Path) -> None:
    secret_file = tmp_path / "db_password"
    secret_file.write_text("FAKEFAKEFAKE-test-password", encoding="utf-8")
    assert "FAKEFAKEFAKE" not in repr(read_secret(secret_file))


def test_hosts_default_to_the_compose_service_name() -> None:
    assert Settings().database_host == "db"


def test_settings_read_app_prefixed_env_vars(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_DATABASE_HOST", "elsewhere")
    monkeypatch.setenv("APP_DATABASE_PASSWORD_FILE", "/tmp/some-secret")  # noqa: S108
    settings = Settings()
    assert settings.database_host == "elsewhere"
    assert settings.database_password_file == Path("/tmp/some-secret")  # noqa: S108


def test_cli_url_defaults_to_the_local_api() -> None:
    assert CliSettings().url == "http://127.0.0.1:8000"


def test_cli_url_reads_todo_api_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TODO_API_URL", "http://example.test:9000")
    assert CliSettings().url == "http://example.test:9000"
