"""Notes routes: create a note and list notes, stored in Postgres."""

from datetime import datetime
from typing import Annotated

import asyncpg
from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field

from todo_api.pool import get_pool

router = APIRouter(prefix="/notes", tags=["notes"])


class NoteCreate(BaseModel):
    """Body of POST /notes."""

    text: Annotated[str, Field(min_length=1, max_length=500)]


class NoteRead(BaseModel):
    """A stored note."""

    id: int
    text: str
    created_at: datetime


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_note(
    body: NoteCreate,
    pool: Annotated[asyncpg.Pool, Depends(get_pool)],
) -> NoteRead:
    """Store a note and return it."""
    row = await pool.fetchrow(
        "INSERT INTO notes (text) VALUES ($1) RETURNING id, text, created_at",
        body.text,
    )
    if row is None:
        msg = "INSERT ... RETURNING gave no row"
        raise RuntimeError(msg)
    return NoteRead(id=row["id"], text=row["text"], created_at=row["created_at"])


@router.get("")
async def list_notes(pool: Annotated[asyncpg.Pool, Depends(get_pool)]) -> list[NoteRead]:
    """Return every note, oldest first."""
    rows = await pool.fetch("SELECT id, text, created_at FROM notes ORDER BY id")
    return [NoteRead(id=r["id"], text=r["text"], created_at=r["created_at"]) for r in rows]
