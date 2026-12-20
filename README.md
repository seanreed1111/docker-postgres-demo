# todo-api: FastAPI + Postgres with Docker Compose

A small notes API (`api` container, FastAPI + asyncpg) talking to Postgres (`db` container).
The `compose.yaml` follows the `writing-docker-compose-files-with-protected-secrets` skill
(stage 2): pinned images, healthchecks, hardened containers, and the database password passed
as a file under `/run/secrets`, never as an environment value.

```mermaid
flowchart LR
  you[127.0.0.1:8000] --> api[api: built locally]
  api -->|waits for healthy, db:5432| db[(db: postgres 18.7)]
  secret[/secrets/db_password.txt/] -.-> api
  secret -.-> db
```

## Run it

```bash
cp .env.example .env            # non-secret settings
bash scripts/make-secrets.sh    # creates secrets/db_password.txt (git-ignored)
docker compose up -d --build --wait
curl http://127.0.0.1:8000/health/db
curl -X POST http://127.0.0.1:8000/notes -H 'content-type: application/json' -d '{"text":"hi"}'
curl http://127.0.0.1:8000/notes
docker compose down             # add -v to also delete the database volume
```

## Routes

| Route | What it does |
|---|---|
| `GET /health` | The app is up (container healthcheck) |
| `GET /health/db` | The app can run a query on Postgres |
| `POST /notes` | Store a note, `{"text": "..."}` (1 to 500 characters) |
| `GET /notes` | List notes, oldest first |

## Tests

```bash
uv run pytest                       # everything; needs Docker
uv run pytest -m "not integration"  # unit tests only, no Docker
```

The integration tests (`src/todo_api/tests/test_stack_integration.py`) build and start the real
stack under a throwaway project name, on a free port, with a fake `FAKEFAKEFAKE` password, so
they never touch your own containers or `secrets/`. They check that:

- both containers become healthy,
- the API answers and reaches Postgres,
- a note posted to the API is stored in Postgres and read back, and survives an API restart,
- the database port is not published,
- the password is not in `docker compose config` or `docker inspect`, and is mounted as a file.

## Checks

```bash
uv run ruff format . && uv run ruff check . && uv run ty check && uv run pytest
```
