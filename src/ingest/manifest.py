"""SQLite-backed manifest of (doc_id -> hash, last_indexed_at). Enables incremental sync."""
from __future__ import annotations

import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

_SCHEMA = """
CREATE TABLE IF NOT EXISTS docs (
    doc_id        TEXT PRIMARY KEY,
    content_hash  TEXT NOT NULL,
    indexed_at    INTEGER NOT NULL
);
"""


class Manifest:
    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        with self._conn() as c:
            c.executescript(_SCHEMA)

    @contextmanager
    def _conn(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.path)
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def get_hash(self, doc_id: str) -> str | None:
        with self._conn() as c:
            row = c.execute("SELECT content_hash FROM docs WHERE doc_id = ?", (doc_id,)).fetchone()
        return row[0] if row else None

    def mark_indexed(self, doc_id: str, content_hash: str) -> None:
        with self._conn() as c:
            c.execute(
                "INSERT INTO docs(doc_id, content_hash, indexed_at) VALUES(?,?,?) "
                "ON CONFLICT(doc_id) DO UPDATE SET content_hash=excluded.content_hash, indexed_at=excluded.indexed_at",
                (doc_id, content_hash, int(time.time())),
            )

    def all_doc_ids(self) -> set[str]:
        with self._conn() as c:
            return {row[0] for row in c.execute("SELECT doc_id FROM docs")}

    def remove(self, doc_id: str) -> None:
        with self._conn() as c:
            c.execute("DELETE FROM docs WHERE doc_id = ?", (doc_id,))
