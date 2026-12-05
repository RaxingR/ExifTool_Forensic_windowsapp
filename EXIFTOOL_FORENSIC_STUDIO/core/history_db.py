"""SQLite analysis history (metadata only, never file contents)."""
from __future__ import annotations

import logging
import sqlite3
import threading
from pathlib import Path
from typing import Optional

from core.models import AnalysisRecord
from core.paths import database_dir

log = logging.getLogger("efs.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS analyses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    analysed_at TEXT NOT NULL,
    path TEXT NOT NULL,
    name TEXT NOT NULL,
    size INTEGER,
    sha256 TEXT,
    file_type TEXT,
    tag_count INTEGER,
    status TEXT,
    exiftool_version TEXT
)
"""


class HistoryDB:
    def __init__(self, path: Optional[Path] = None):
        self._path = Path(path) if path else database_dir() / "history.sqlite3"
        self._lock = threading.Lock()
        try:
            with self._connect() as con:
                con.execute(SCHEMA)
        except sqlite3.Error as exc:
            log.error("History database unavailable: %s", exc)

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self._path, timeout=10)

    def add(self, rec: AnalysisRecord) -> None:
        try:
            with self._lock, self._connect() as con:
                con.execute(
                    "INSERT INTO analyses (analysed_at, path, name, size, sha256, file_type, tag_count, status, exiftool_version)"
                    " VALUES (?,?,?,?,?,?,?,?,?)",
                    (rec.extracted_at, rec.path, rec.name, rec.size, rec.sha256,
                     rec.result.value("FileType"), rec.result.tag_count, rec.status, rec.result.exiftool_version))
        except sqlite3.Error as exc:
            log.error("Could not write history: %s", exc)

    def recent(self, limit: int = 50) -> list[dict]:
        try:
            with self._lock, self._connect() as con:
                con.row_factory = sqlite3.Row
                rows = con.execute("SELECT * FROM analyses ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
                return [dict(r) for r in rows]
        except sqlite3.Error as exc:
            log.error("Could not read history: %s", exc)
            return []

    def clear(self) -> None:
        try:
            with self._lock, self._connect() as con:
                con.execute("DELETE FROM analyses")
        except sqlite3.Error as exc:
            log.error("Could not clear history: %s", exc)
