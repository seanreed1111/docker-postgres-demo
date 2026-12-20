"""End-to-end tests: build and run the real compose stack (api + Postgres) and call it.

The stack runs under its own project name, on a free port, with throwaway secrets that
contain FAKEFAKEFAKE, so it never touches your dev containers, volume or secrets/.
"""

import json
import secrets
import shutil
import socket
import subprocess
from collections.abc import Iterator
from pathlib import Path

import httpx2
import pytest

from todo_api.cli import main as cli_main

pytestmark = pytest.mark.integration

PROJECT_ROOT = Path(__file__).resolve().parents[3]
FAKE_PASSWORD = f"FAKEFAKEFAKE-{secrets.token_hex(8)}"


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


class Stack:
    """A running compose project, driven through the docker CLI."""

    def __init__(self, project: str, env_file: Path, port: int) -> None:
        self.project = project
        self.env_file = env_file
        self.base_url = f"http://127.0.0.1:{port}"

    def compose(
        self, *args: str, check: bool = True, timeout: int = 900
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["docker", "compose", "-p", self.project, "--env-file", str(self.env_file), *args],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            check=check,
            timeout=timeout,
        )


@pytest.fixture(scope="module")
def stack(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Stack]:
    if shutil.which("docker") is None:
        pytest.skip("docker is not installed")
    secrets_dir = tmp_path_factory.mktemp("secrets")
    secrets_dir.chmod(0o755)  # the containers run as other users and must read the mount
    password_file = secrets_dir / "db_password.txt"
    password_file.write_text(FAKE_PASSWORD, encoding="utf-8")
    password_file.chmod(0o644)

    port = _free_port()
    # Settings reach compose through an env file, so the test never reads os.environ.
    env_file = secrets_dir / "compose.env"
    env_file.write_text(
        f"SECRETS_DIR={secrets_dir}\nPOSTGRES_DB=todo_test\nPOSTGRES_USER=todo_test\nAPP_PORT={port}\n",
        encoding="utf-8",
    )
    running = Stack(f"todo-api-test-{secrets.token_hex(3)}", env_file, port)
    try:
        up = running.compose("up", "-d", "--build", "--wait", check=False)
        if up.returncode != 0:
            logs = running.compose("logs", "--no-color", check=False).stdout
            pytest.fail(f"docker compose up failed:\n{up.stderr}\n{logs}")
        yield running
    finally:
        running.compose("down", "-v", "--remove-orphans", check=False)


@pytest.fixture
def client(stack: Stack) -> Iterator[httpx2.Client]:
    with httpx2.Client(base_url=stack.base_url, timeout=10) as http:
        yield http


def test_both_containers_are_healthy(stack: Stack) -> None:
    result = stack.compose("ps", "--format", "{{.Service}} {{.Health}}")
    states = dict(line.split(" ", 1) for line in result.stdout.splitlines() if line.strip())
    assert states == {"api": "healthy", "db": "healthy"}


def test_api_health_route_answers(client: httpx2.Client) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_api_reaches_postgres(client: httpx2.Client) -> None:
    response = client.get("/health/db")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_a_note_is_stored_in_postgres_and_read_back(client: httpx2.Client) -> None:
    created = client.post("/notes", json={"text": "hello from the test"})
    assert created.status_code == 201
    note = created.json()
    assert note["text"] == "hello from the test"
    listed = client.get("/notes")
    assert listed.status_code == 200
    assert note in listed.json()


def test_notes_survive_an_api_restart(stack: Stack, client: httpx2.Client) -> None:
    text = f"persisted-{secrets.token_hex(4)}"
    assert client.post("/notes", json={"text": text}).status_code == 201
    stack.compose("restart", "api")
    stack.compose("up", "-d", "--wait")  # returns once api is healthy again
    texts = [item["text"] for item in client.get("/notes").json()]
    assert text in texts


def test_empty_note_is_rejected(client: httpx2.Client) -> None:
    assert client.post("/notes", json={"text": ""}).status_code == 422


def test_the_database_port_is_not_published(stack: Stack) -> None:
    result = stack.compose("ps", "db", "--format", "{{json .Publishers}}")
    publishers = json.loads(result.stdout)
    assert isinstance(publishers, list)
    assert all(entry["PublishedPort"] == 0 for entry in publishers)


def test_the_password_is_not_in_the_compose_config_or_the_container_env(stack: Stack) -> None:
    config = stack.compose("config").stdout
    assert FAKE_PASSWORD not in config
    for service in ("api", "db"):
        container_id = stack.compose("ps", "-q", service).stdout.strip()
        inspected = subprocess.run(
            ["docker", "inspect", container_id],
            capture_output=True,
            text=True,
            check=True,
        ).stdout
        assert FAKE_PASSWORD not in inspected


def test_the_secret_is_mounted_as_a_file_in_the_api_container(stack: Stack) -> None:
    result = stack.compose("exec", "-T", "api", "cat", "/run/secrets/db_password")
    assert result.stdout == FAKE_PASSWORD


def test_the_cli_adds_and_lists_a_note_through_the_real_stack(
    stack: Stack, capsys: pytest.CaptureFixture[str]
) -> None:
    text = f"from-the-cli-{secrets.token_hex(4)}"
    assert cli_main(["--url", stack.base_url, "db"]) == 0
    assert cli_main(["--url", stack.base_url, "add", text]) == 0
    capsys.readouterr()
    assert cli_main(["--url", stack.base_url, "list"]) == 0
    assert text in capsys.readouterr().out
