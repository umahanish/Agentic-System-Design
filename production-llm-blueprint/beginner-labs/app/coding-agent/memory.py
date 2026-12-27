"""memory.py: what the agent keeps between conversations.

Two tables: messages (each turn of each conversation) and notes (facts the agent chose to save).

DATABASE_URL picks where they live:
    sqlite:///memory.db                              a file next to the code (the default, nothing to install)
    postgresql://agent:PASSWORD@db:5432/agent        the PostgreSQL container (labs 3, 4 and 7)
"""

from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager

SQLITE_TABLES = """
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    text TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""

# The same tables as db/init.sql, so the agent also works against an empty PostgreSQL database.
POSTGRES_TABLES = """
CREATE TABLE IF NOT EXISTS messages (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    session_id TEXT NOT NULL,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS messages_session ON messages (session_id, id);
CREATE TABLE IF NOT EXISTS notes (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    session_id TEXT NOT NULL,
    text TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
"""


class Memory:
    def __init__(self, url: str | None = None):
        self.url = url or os.getenv("DATABASE_URL", "sqlite:///memory.db")
        self.postgres = self.url.startswith(("postgresql://", "postgres://"))
        self._ready = False

    @contextmanager
    def _connect(self):
        if self.postgres:
            import psycopg  # installed in the Docker image; not needed for SQLite

            with psycopg.connect(self.url, autocommit=True, connect_timeout=5) as conn:
                yield conn
        else:
            conn = sqlite3.connect(self.url.removeprefix("sqlite:///"), timeout=5)
            try:
                yield conn
                conn.commit()
            finally:
                conn.close()

    def _run(self, sql: str, params: tuple = (), fetch: bool = False) -> list[tuple]:
        if not self._ready:
            self._ready = True
            with self._connect() as conn:
                for statement in (POSTGRES_TABLES if self.postgres else SQLITE_TABLES).split(";"):
                    if statement.strip():
                        conn.execute(statement)
        if self.postgres:
            sql = sql.replace("?", "%s")
        with self._connect() as conn:
            cur = conn.execute(sql, params)
            return cur.fetchall() if fetch else []

    def add_message(self, session_id: str, role: str, content: str) -> None:
        self._run("INSERT INTO messages (session_id, role, content) VALUES (?, ?, ?)", (session_id, role, content))

    def history(self, session_id: str, limit: int = 10) -> list[dict]:
        rows = self._run("SELECT role, content FROM messages WHERE session_id = ? ORDER BY id DESC LIMIT ?",
                         (session_id, limit), fetch=True)
        return [{"role": r, "content": c} for r, c in reversed(rows)]

    def add_note(self, session_id: str, text: str) -> None:
        self._run("INSERT INTO notes (session_id, text) VALUES (?, ?)", (session_id, text))

    def notes(self, session_id: str) -> list[str]:
        """This conversation's notes, plus the notes the scheduled jobs wrote for everyone."""
        return [r[0] for r in self._run("SELECT text FROM notes WHERE session_id IN (?, 'schedules') ORDER BY id",
                                        (session_id,), fetch=True)]

    def counts_since(self, hours: int = 24) -> tuple[int, int]:
        """(messages, conversations) in the last few hours; the schedule's daily summary uses it."""
        if self.postgres:
            where = "created_at > now() - make_interval(hours => ?)"
        else:
            where = "created_at > datetime('now', '-' || ? || ' hours')"
        row = self._run(f"SELECT COUNT(*), COUNT(DISTINCT session_id) FROM messages WHERE {where}",  # noqa: S608
                        (hours,), fetch=True)[0]
        return int(row[0]), int(row[1])

    def ping(self) -> tuple[bool, str]:
        self._run("SELECT 1", fetch=True)
        kind = "PostgreSQL" if self.postgres else "SQLite file " + self.url.removeprefix("sqlite:///")
        return True, f"{kind} answers"
