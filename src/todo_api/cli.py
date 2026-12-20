"""Command-line client for the notes API. Run with: uv run todo-api --help."""

import argparse
import os
import sys
from collections.abc import Sequence

import httpx2

DEFAULT_URL = "http://127.0.0.1:8000"


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser: a global --url and four subcommands."""
    parser = argparse.ArgumentParser(prog="todo-api", description="Talk to the notes API.")
    parser.add_argument(
        "--url",
        default=os.environ.get("TODO_API_URL", DEFAULT_URL),
        help=f"API base URL (env TODO_API_URL, default {DEFAULT_URL})",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("health", help="check that the API is up")
    commands.add_parser("db", help="check that the API can reach Postgres")
    add = commands.add_parser("add", help="store a note")
    add.add_argument("text", help="the note text (1 to 500 characters)")
    commands.add_parser("list", help="list all notes, oldest first")
    return parser


def _write(line: str) -> None:
    sys.stdout.write(f"{line}\n")


def _fail(message: str) -> int:
    sys.stderr.write(f"error: {message}\n")
    return 1


def _dispatch(client: httpx2.Client, args: argparse.Namespace) -> None:
    """Call the endpoint for the chosen command and print the result."""
    if args.command == "health":
        _write(client.get("/health").raise_for_status().json()["status"])
    elif args.command == "db":
        _write(client.get("/health/db").raise_for_status().json()["status"])
    elif args.command == "add":
        note = client.post("/notes", json={"text": args.text}).raise_for_status().json()
        _write(f"added note {note['id']}")
    else:
        notes = client.get("/notes").raise_for_status().json()
        for note in notes:
            _write(f"{note['id']}\t{note['created_at']}\t{note['text']}")
        if not notes:
            _write("no notes yet")


def main(
    argv: Sequence[str] | None = None,
    *,
    transport: httpx2.BaseTransport | None = None,
) -> int:
    """Run the CLI and return the exit code: 0 on success, 1 on any API or network error.

    Args:
        argv: Arguments without the program name; None means sys.argv.
        transport: A custom httpx2 transport, so tests can fake the server.

    Returns:
        The process exit code.

    """
    args = build_parser().parse_args(argv)
    try:
        with httpx2.Client(base_url=args.url, timeout=10, transport=transport) as client:
            _dispatch(client, args)
    except httpx2.HTTPStatusError as error:
        return _fail(f"{error.response.status_code} from {error.request.url}")
    except httpx2.TransportError as error:
        return _fail(f"cannot reach {args.url}: {error}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
