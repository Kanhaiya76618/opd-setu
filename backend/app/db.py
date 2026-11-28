"""SQLite storage (ARCHITECTURE section 3/4): `<DATA_DIR>/opd_setu.db`, tables created on startup.

Tables:
- sessions   (id, data JSON = Session, created_at, updated_at)
- queue      (token PK, number, department, room, session_id, patient_name, status,
              summary_en, needs_review, created_at)
- grievances (id, session_id, status, data JSON = Grievance, created_at)
- trace      (id autoincrement, ts, session_id, agent, action, input_summary, output_summary,
              provider, decided_by, latency_ms)

One process-wide connection guarded by a lock: calls are short and local, so they are
safe to make from async handlers. `init_db()` is called by the app lifespan (and by tests
with a temporary directory).
"""

from __future__ import annotations

import logging
import sqlite3
import tempfile
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from .config import ROOT_DIR
from .models import Grievance, QueueItem, Session, TraceEvent

log = logging.getLogger(__name__)

DB_FILENAME = "opd_setu.db"

_SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
    id          TEXT PRIMARY KEY,
    data        TEXT NOT NULL,
    created_at  TEXT NOT NULL,
    updated_at  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS queue (
    token         TEXT PRIMARY KEY,
    number        INTEGER NOT NULL,
    department    TEXT NOT NULL,
    room          TEXT NOT NULL,
    session_id    TEXT NOT NULL,
    patient_name  TEXT,
    status        TEXT NOT NULL,
    summary_en    TEXT,
    needs_review  INTEGER NOT NULL DEFAULT 0,
    created_at    TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_queue_department ON queue(department, number);
CREATE TABLE IF NOT EXISTS grievances (
    id          TEXT PRIMARY KEY,
    session_id  TEXT,
    status      TEXT NOT NULL,
    data        TEXT NOT NULL,
    created_at  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS trace (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    ts              TEXT NOT NULL,
    session_id      TEXT,
    agent           TEXT NOT NULL,
    action          TEXT NOT NULL,
    input_summary   TEXT NOT NULL,
    output_summary  TEXT NOT NULL,
    provider        TEXT NOT NULL,
    decided_by      TEXT NOT NULL,
    latency_ms      REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_trace_session ON trace(session_id, id);
"""

_lock = threading.RLock()
_conn: sqlite3.Connection | None = None
_db_path: Path | None = None


# --------------------------------------------------------------------------- setup


def _writable(directory: Path) -> bool:
    try:
        directory.mkdir(parents=True, exist_ok=True)
        probe = directory / ".write-test"
        probe.write_text("ok")
        probe.unlink()
        return True
    except OSError:
        return False


def resolve_data_dir(preferred: Path) -> Path:
    """`preferred` (DATA_DIR, default /data) if writable, else ./data, else a temp dir."""
    for candidate in (preferred, ROOT_DIR / "data", Path(tempfile.gettempdir()) / "opd-setu"):
        if _writable(candidate):
            if candidate != preferred:
                log.warning("DATA_DIR %s is not writable; using %s", preferred, candidate)
            return candidate
    raise RuntimeError("No writable data directory for the SQLite database")


def init_db(data_dir: Path | None = None) -> Path:
    """Open (or create) the database and its tables. Returns the database file path."""
    global _conn, _db_path
    if data_dir is None:
        from .config import get_settings

        data_dir = get_settings().data_dir
    path = resolve_data_dir(Path(data_dir)) / DB_FILENAME
    with _lock:
        if _conn is not None:
            _conn.close()
        conn = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        conn.executescript(_SCHEMA)
        _conn, _db_path = conn, path
    return path


def db_path() -> Path | None:
    return _db_path


def close_db() -> None:
    global _conn
    with _lock:
        if _conn is not None:
            _conn.close()
            _conn = None


@contextmanager
def connection() -> Iterator[sqlite3.Connection]:
    """Yield the shared connection under the lock (initialising it on first use)."""
    with _lock:
        if _conn is None:
            init_db()
        assert _conn is not None
        yield _conn


# --------------------------------------------------------------------------- sessions


def save_session(session: Session) -> Session:
    with connection() as conn:
        conn.execute(
            "INSERT INTO sessions (id, data, created_at, updated_at) VALUES (?, ?, ?, ?) "
            "ON CONFLICT(id) DO UPDATE SET data = excluded.data, updated_at = excluded.updated_at",
            (session.id, session.model_dump_json(), session.created_at, session.updated_at),
        )
    return session


def get_session(session_id: str) -> Session | None:
    with connection() as conn:
        row = conn.execute("SELECT data FROM sessions WHERE id = ?", (session_id,)).fetchone()
    return Session.model_validate_json(row["data"]) if row else None


def list_sessions(limit: int = 100) -> list[Session]:
    with connection() as conn:
        rows = conn.execute(
            "SELECT data FROM sessions ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()
    return [Session.model_validate_json(r["data"]) for r in rows]


# --------------------------------------------------------------------------- queue


def next_token_number(department: str) -> int:
    """Next sequential number for a department's tokens (DN-001, DN-002, ...)."""
    with connection() as conn:
        row = conn.execute(
            "SELECT COALESCE(MAX(number), 0) + 1 AS n FROM queue WHERE department = ?",
            (department,),
        ).fetchone()
    return int(row["n"])


def _queue_item(row: sqlite3.Row) -> QueueItem:
    return QueueItem(
        token=row["token"],
        department=row["department"],
        room=row["room"],
        session_id=row["session_id"],
        patient_name=row["patient_name"],
        status=row["status"],
        summary_en=row["summary_en"],
        needs_review=bool(row["needs_review"]),
        created_at=row["created_at"],
    )


def upsert_queue_item(item: QueueItem, number: int | None = None) -> QueueItem:
    """Insert or update a queue row. `number` defaults to the digits in the token."""
    if number is None:
        digits = "".join(ch for ch in item.token if ch.isdigit())
        number = int(digits) if digits else 0
    with connection() as conn:
        conn.execute(
            "INSERT INTO queue (token, number, department, room, session_id, patient_name, status,"
            " summary_en, needs_review, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"
            " ON CONFLICT(token) DO UPDATE SET department = excluded.department,"
            " room = excluded.room, session_id = excluded.session_id,"
            " patient_name = excluded.patient_name, status = excluded.status,"
            " summary_en = excluded.summary_en, needs_review = excluded.needs_review",
            (
                item.token,
                number,
                item.department,
                item.room,
                item.session_id,
                item.patient_name,
                item.status,
                item.summary_en,
                int(item.needs_review),
                item.created_at,
            ),
        )
    return item


def get_queue_item(token: str) -> QueueItem | None:
    with connection() as conn:
        row = conn.execute("SELECT * FROM queue WHERE token = ?", (token,)).fetchone()
    return _queue_item(row) if row else None


def list_queue(department: str | None = None, include_done: bool = True) -> list[QueueItem]:
    sql = "SELECT * FROM queue WHERE 1 = 1"
    params: list[object] = []
    if department:
        sql += " AND department = ?"
        params.append(department)
    if not include_done:
        sql += " AND status != 'done'"
    sql += " ORDER BY created_at, number"
    with connection() as conn:
        rows = conn.execute(sql, params).fetchall()
    return [_queue_item(r) for r in rows]


# --------------------------------------------------------------------------- grievances


def save_grievance(grievance: Grievance) -> Grievance:
    with connection() as conn:
        conn.execute(
            "INSERT INTO grievances (id, session_id, status, data, created_at)"
            " VALUES (?, ?, ?, ?, ?) ON CONFLICT(id) DO UPDATE SET session_id = excluded.session_id,"
            " status = excluded.status, data = excluded.data",
            (
                grievance.id,
                grievance.session_id,
                grievance.status,
                grievance.model_dump_json(),
                grievance.created_at,
            ),
        )
    return grievance


def get_grievance(grievance_id: str) -> Grievance | None:
    with connection() as conn:
        row = conn.execute("SELECT data FROM grievances WHERE id = ?", (grievance_id,)).fetchone()
    return Grievance.model_validate_json(row["data"]) if row else None


def list_grievances(limit: int = 200) -> list[Grievance]:
    with connection() as conn:
        rows = conn.execute(
            "SELECT data FROM grievances ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()
    return [Grievance.model_validate_json(r["data"]) for r in rows]


# --------------------------------------------------------------------------- trace


def add_trace(event: TraceEvent) -> TraceEvent:
    with connection() as conn:
        conn.execute(
            "INSERT INTO trace (ts, session_id, agent, action, input_summary, output_summary,"
            " provider, decided_by, latency_ms) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                event.ts,
                event.session_id,
                event.agent,
                event.action,
                event.input_summary,
                event.output_summary,
                event.provider,
                event.decided_by,
                float(event.latency_ms),
            ),
        )
    return event


def list_trace(session_id: str | None = None, limit: int = 500) -> list[TraceEvent]:
    """Trace events oldest-first (the last `limit` of them)."""
    if session_id:
        sql = "SELECT * FROM trace WHERE session_id = ? ORDER BY id DESC LIMIT ?"
        params: tuple[object, ...] = (session_id, limit)
    else:
        sql = "SELECT * FROM trace ORDER BY id DESC LIMIT ?"
        params = (limit,)
    with connection() as conn:
        rows = conn.execute(sql, params).fetchall()
    return [
        TraceEvent(
            ts=r["ts"],
            session_id=r["session_id"],
            agent=r["agent"],
            action=r["action"],
            input_summary=r["input_summary"],
            output_summary=r["output_summary"],
            provider=r["provider"],
            decided_by=r["decided_by"],
            latency_ms=r["latency_ms"],
        )
        for r in reversed(rows)
    ]
