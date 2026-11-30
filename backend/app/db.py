"""SQLite storage (ARCHITECTURE section 3/4): `<DATA_DIR>/opd_setu.db`, tables created on startup.

Tables:
- sessions   (id, data JSON = Session, created_at, updated_at)
- queue      ((day, token) PK, number, department, room, session_id, patient_name, status,
              summary_en, needs_review, created_at). Token numbers restart every day (IST):
              DN-001, DN-002, ... per department per day.
- grievances (id, session_id, status, data JSON = Grievance, created_at)
- trace      (id autoincrement, ts, session_id, agent, action, input_summary, output_summary,
              provider, decided_by, latency_ms)
- alerts     (id autoincrement, ts, session_id, data JSON = redflag.alert payload, ack_at)
- patients, patient_tokens   mobile sign-in (no OTP)
- doctors    (id slug, name, department, pin_salt, pin_hash, created_at): seeded demo doctors
- staff_tokens (token, created_at, expires_at, role doctor|desk, doctor_id)
- sequences  ((day, name) PK, value): per-day numbers such as emergency references
- counters   (id 1..N, status free|busy, session_id, assigned_at): emergency counters
- emergency_waitlist (seq autoincrement = FIFO order, session_id UNIQUE, emergency_ref, since_ts)

One process-wide connection guarded by a lock: calls are short and local, so they are
safe to make from async handlers. `init_db()` is called by the app lifespan (and by tests
with a temporary directory).
"""

from __future__ import annotations

import json
import logging
import sqlite3
import tempfile
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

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
    day           TEXT NOT NULL,
    token         TEXT NOT NULL,
    number        INTEGER NOT NULL,
    department    TEXT NOT NULL,
    room          TEXT NOT NULL,
    session_id    TEXT NOT NULL,
    patient_name  TEXT,
    status        TEXT NOT NULL,
    summary_en    TEXT,
    needs_review  INTEGER NOT NULL DEFAULT 0,
    created_at    TEXT NOT NULL,
    PRIMARY KEY (day, token)
);
CREATE INDEX IF NOT EXISTS idx_queue_department ON queue(day, department, number);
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
CREATE TABLE IF NOT EXISTS alerts (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    ts          TEXT NOT NULL,
    session_id  TEXT,
    data        TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS patients (
    id          TEXT PRIMARY KEY,
    mobile      TEXT NOT NULL UNIQUE,
    name        TEXT,
    created_at  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS patient_tokens (
    token       TEXT PRIMARY KEY,
    patient_id  TEXT NOT NULL,
    created_at  TEXT NOT NULL,
    expires_at  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS staff_tokens (
    token       TEXT PRIMARY KEY,
    created_at  TEXT NOT NULL,
    expires_at  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS doctors (
    id          TEXT PRIMARY KEY,
    name        TEXT NOT NULL,
    department  TEXT NOT NULL,
    pin_salt    TEXT NOT NULL,
    pin_hash    TEXT NOT NULL,
    created_at  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sequences (
    day    TEXT NOT NULL,
    name   TEXT NOT NULL,
    value  INTEGER NOT NULL,
    PRIMARY KEY (day, name)
);
CREATE TABLE IF NOT EXISTS counters (
    id           INTEGER PRIMARY KEY,
    status       TEXT NOT NULL DEFAULT 'free',
    session_id   TEXT,
    assigned_at  TEXT
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_counters_session ON counters(session_id)
    WHERE session_id IS NOT NULL;
CREATE TABLE IF NOT EXISTS emergency_waitlist (
    seq            INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id     TEXT NOT NULL UNIQUE,
    emergency_ref  TEXT,
    since_ts       TEXT NOT NULL
);
"""

# Columns added after the first deployment: (table, column, declaration). Added with a
# guarded ALTER TABLE so an existing /data volume keeps its rows.
_ADDED_COLUMNS = [
    ("sessions", "patient_id", "TEXT"),
    ("alerts", "ack_at", "TEXT"),
    ("staff_tokens", "role", "TEXT"),  # NULL on tokens from the old shared PIN = desk
    ("staff_tokens", "doctor_id", "TEXT"),
]

DEFAULT_COUNTERS = 3

IST = timezone(timedelta(hours=5, minutes=30))  # hospital clock; India has no DST


def today() -> str:
    """Hospital date (IST) as YYYY-MM-DD: token numbers restart each day."""
    return datetime.now(IST).date().isoformat()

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
        _migrate(conn)
        conn.executescript(_SCHEMA)
        _add_columns(conn)
        if conn.execute("SELECT COUNT(*) FROM counters").fetchone()[0] == 0:
            _sync_counters(conn, DEFAULT_COUNTERS)
        _conn, _db_path = conn, path
    return path


def _migrate(conn: sqlite3.Connection) -> None:
    """Scaffold databases had a queue keyed by token only; tokens now restart daily."""
    cols = [r[1] for r in conn.execute("PRAGMA table_info(queue)").fetchall()]
    if cols and "day" not in cols:
        log.warning("Upgrading the queue table to per-day tokens (old queue rows dropped)")
        conn.execute("DROP TABLE queue")
    # Before 30 Nov evening `counters` held per-day sequences (day, name, value); that table is
    # now `sequences` and `counters` holds the emergency counters.
    cols = [r[1] for r in conn.execute("PRAGMA table_info(counters)").fetchall()]
    if cols and "name" in cols:
        has_sequences = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'sequences'").fetchone()
        if has_sequences:
            conn.execute("DROP TABLE counters")
        else:
            log.warning("Renaming the old per-day counters table to sequences")
            conn.execute("ALTER TABLE counters RENAME TO sequences")


def _add_columns(conn: sqlite3.Connection) -> None:
    for table, column, decl in _ADDED_COLUMNS:
        cols = {r[1] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()}
        if column not in cols:
            try:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {decl}")
            except sqlite3.OperationalError as exc:  # another worker added it first
                if "duplicate column" not in str(exc).lower():
                    raise
    conn.execute("CREATE INDEX IF NOT EXISTS idx_sessions_patient ON sessions(patient_id, created_at)")


def db_path() -> Path | None:
    return _db_path


def data_dir() -> Path:
    """The directory actually used for the database (and evidence clips)."""
    if _db_path is None:
        init_db()
    assert _db_path is not None
    return _db_path.parent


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


def next_token_number(department: str, day: str | None = None) -> int:
    """Next sequential number for a department's tokens today (DN-001, DN-002, ...)."""
    with connection() as conn:
        row = conn.execute(
            "SELECT COALESCE(MAX(number), 0) + 1 AS n FROM queue WHERE day = ? AND department = ?",
            (day or today(), department),
        ).fetchone()
    return int(row["n"])


def allocate_token(item_for: Any, code: str) -> tuple[str, int]:
    """Atomically pick today's next number for `item_for.department` and insert the row.

    `item_for` is a QueueItem whose `token` is ignored; returns (token, number).
    """
    day = today()
    with connection() as conn:
        row = conn.execute(
            "SELECT COALESCE(MAX(number), 0) + 1 AS n FROM queue WHERE day = ? AND department = ?",
            (day, item_for.department),
        ).fetchone()
        number = int(row["n"])
        token = f"{code}-{number:03d}"
        item = item_for.model_copy(update={"token": token})
        _upsert(conn, item, number, day)
    return token, number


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


def _upsert(conn: sqlite3.Connection, item: QueueItem, number: int, day: str) -> None:
    conn.execute(
        "INSERT INTO queue (day, token, number, department, room, session_id, patient_name,"
        " status, summary_en, needs_review, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"
        " ON CONFLICT(day, token) DO UPDATE SET department = excluded.department,"
        " room = excluded.room, session_id = excluded.session_id,"
        " patient_name = excluded.patient_name, status = excluded.status,"
        " summary_en = excluded.summary_en, needs_review = excluded.needs_review",
        (
            day,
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


def upsert_queue_item(
    item: QueueItem, number: int | None = None, day: str | None = None
) -> QueueItem:
    """Insert or update a queue row (today's by default). `number` defaults to the token digits."""
    if number is None:
        digits = "".join(ch for ch in item.token if ch.isdigit())
        number = int(digits) if digits else 0
    with connection() as conn:
        if day is None:
            row = conn.execute(
                "SELECT day FROM queue WHERE token = ? AND session_id = ? ORDER BY day DESC LIMIT 1",
                (item.token, item.session_id),
            ).fetchone()
            day = row["day"] if row else today()
        _upsert(conn, item, number, day)
    return item


def get_queue_item(token: str) -> QueueItem | None:
    """Today's item for `token` (else the most recent day's)."""
    with connection() as conn:
        row = conn.execute(
            "SELECT * FROM queue WHERE token = ? ORDER BY day DESC LIMIT 1", (token,)
        ).fetchone()
    return _queue_item(row) if row else None


def get_queue_item_for_session(session_id: str) -> QueueItem | None:
    with connection() as conn:
        row = conn.execute(
            "SELECT * FROM queue WHERE session_id = ? ORDER BY day DESC LIMIT 1", (session_id,)
        ).fetchone()
    return _queue_item(row) if row else None


def list_queue(
    department: str | None = None, include_done: bool = True, day: str | None = None
) -> list[QueueItem]:
    """Today's queue (or `day`'s), oldest first."""
    sql = "SELECT * FROM queue WHERE day = ?"
    params: list[object] = [day or today()]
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


def next_grievance_number(prefix: str) -> int:
    """Next sequence number for ids like `<prefix>000123` (prefix e.g. "OPD-GRV-2026-")."""
    with connection() as conn:
        rows = conn.execute(
            "SELECT id FROM grievances WHERE id LIKE ?", (prefix + "%",)
        ).fetchall()
    numbers = [int(r["id"][len(prefix) :]) for r in rows if r["id"][len(prefix) :].isdigit()]
    return max(numbers, default=0) + 1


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


# --------------------------------------------------------------------------- alerts


def add_alert(payload: dict[str, Any]) -> dict[str, Any]:
    """Store a `redflag.alert` payload so the desk can reload recent alerts."""
    with connection() as conn:
        conn.execute(
            "INSERT INTO alerts (ts, session_id, data) VALUES (?, ?, ?)",
            (payload.get("ts", ""), payload.get("session_id"), json.dumps(payload, ensure_ascii=False)),
        )
    return payload


def list_alerts(limit: int = 50) -> list[dict[str, Any]]:
    """Recent red-flag alerts, newest first."""
    with connection() as conn:
        rows = conn.execute("SELECT data FROM alerts ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return [json.loads(r["data"]) for r in rows]


def latest_alert(session_id: str) -> dict[str, Any] | None:
    with connection() as conn:
        row = conn.execute("SELECT data FROM alerts WHERE session_id = ? ORDER BY id DESC LIMIT 1",
                           (session_id,)).fetchone()
    return json.loads(row["data"]) if row else None


def update_alert(session_id: str, changes: dict[str, Any]) -> dict[str, Any] | None:
    """Merge `changes` into a session's latest alert payload (e.g. its new counter)."""
    with connection() as conn:
        row = conn.execute("SELECT id, data FROM alerts WHERE session_id = ? ORDER BY id DESC LIMIT 1",
                           (session_id,)).fetchone()
        if row is None:
            return None
        payload = {**json.loads(row["data"]), **changes}
        conn.execute("UPDATE alerts SET data = ? WHERE id = ?", (json.dumps(payload, ensure_ascii=False), row["id"]))
    return payload


def ack_alert_if_open(session_id: str, ack_at: str) -> dict[str, Any] | None:
    """Acknowledge a session's latest alert unless it already is."""
    with _lock:
        alert = latest_alert(session_id)
        if alert is None or alert.get("ack_at"):
            return alert
        return ack_alert(session_id, ack_at)


def ack_alert(session_id: str, ack_at: str) -> dict[str, Any] | None:
    """Mark the latest alert of a session acknowledged; returns the updated payload."""
    with connection() as conn:
        row = conn.execute(
            "SELECT id, data FROM alerts WHERE session_id = ? ORDER BY id DESC LIMIT 1", (session_id,)
        ).fetchone()
        if row is None:
            return None
        payload = json.loads(row["data"])
        payload["ack_at"] = ack_at
        conn.execute("UPDATE alerts SET data = ?, ack_at = ? WHERE id = ?",
                     (json.dumps(payload, ensure_ascii=False), ack_at, row["id"]))
    return payload


# --------------------------------------------------------------------------- sequences


def _next_sequence(conn: sqlite3.Connection, name: str, day: str) -> int:
    conn.execute(
        "INSERT INTO sequences (day, name, value) VALUES (?, ?, 1)"
        " ON CONFLICT(day, name) DO UPDATE SET value = value + 1",
        (day, name),
    )
    row = conn.execute("SELECT value FROM sequences WHERE day = ? AND name = ?", (day, name)).fetchone()
    return int(row["value"])


def next_counter(name: str, day: str | None = None) -> int:
    """Atomic per-day sequence (e.g. emergency references): 1, 2, 3, ..."""
    with connection() as conn:
        return _next_sequence(conn, name, day or today())


def _emergency_ref(conn: sqlite3.Connection) -> str:
    day = today()
    return f"EM-{day.replace('-', '')}-{_next_sequence(conn, 'emergency', day):03d}"


def next_emergency_ref() -> str:
    """EM-20261130-007: hospital date (IST) + that day's emergency number."""
    with connection() as conn:
        return _emergency_ref(conn)


# --------------------------------------------------------------------------- emergency counters
#
# Allocation and release each run in ONE SQLite write transaction (`BEGIN IMMEDIATE`) while
# holding the process-wide connection lock, so two red flags can never get the same counter
# (threads share the lock; other processes wait on SQLite's write lock).


@contextmanager
def _immediate() -> Iterator[sqlite3.Connection]:
    """`BEGIN IMMEDIATE` ... `COMMIT` (or `ROLLBACK`) on the shared connection, under the lock."""
    with connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        try:
            yield conn
        except BaseException:
            conn.execute("ROLLBACK")
            raise
        conn.execute("COMMIT")


_counter_limit = DEFAULT_COUNTERS


def _sync_counters(conn: sqlite3.Connection, n: int) -> None:
    global _counter_limit
    _counter_limit = n
    conn.executemany("INSERT OR IGNORE INTO counters (id, status) VALUES (?, 'free')",
                     [(i,) for i in range(1, n + 1)])
    # Counters above N go away once free (a busy one is removed when it is released).
    conn.execute("DELETE FROM counters WHERE id > ? AND status = 'free'", (n,))


def sync_counters(n: int) -> None:
    """Create emergency counters 1..n (EMERGENCY_COUNTERS) on startup; keeps busy ones."""
    with _immediate() as conn:
        _sync_counters(conn, max(1, n))
    log.info("Emergency counters: 1..%d", n)


def _wait_position(conn: sqlite3.Connection, session_id: str) -> int | None:
    row = conn.execute("SELECT seq FROM emergency_waitlist WHERE session_id = ?", (session_id,)).fetchone()
    if row is None:
        return None
    return int(conn.execute("SELECT COUNT(*) FROM emergency_waitlist WHERE seq <= ?",
                            (row["seq"],)).fetchone()[0])


def allocate_emergency(session_id: str, emergency_ref: str | None, now: str) -> tuple[str, int | None, int | None]:
    """Give a red-flag session its reference and the lowest free counter, atomically.

    Returns (emergency_ref, counter, wait_position): exactly one of counter / wait_position is
    set. With every counter busy the session joins the FIFO waitlist. Idempotent per session.
    """
    with _immediate() as conn:
        ref = emergency_ref or _emergency_ref(conn)
        row = conn.execute("SELECT id FROM counters WHERE session_id = ?", (session_id,)).fetchone()
        if row is not None:
            return ref, int(row["id"]), None
        position = _wait_position(conn, session_id)
        if position is not None:
            return ref, None, position
        row = conn.execute(
            "SELECT id FROM counters WHERE status = 'free' AND id <= ? ORDER BY id LIMIT 1",
            (_counter_limit,),
        ).fetchone()
        if row is not None:
            conn.execute("UPDATE counters SET status = 'busy', session_id = ?, assigned_at = ? WHERE id = ?",
                         (session_id, now, row["id"]))
            return ref, int(row["id"]), None
        conn.execute("INSERT INTO emergency_waitlist (session_id, emergency_ref, since_ts) VALUES (?, ?, ?)",
                     (session_id, ref, now))
        return ref, None, _wait_position(conn, session_id)


def release_counter(counter_id: int, now: str) -> tuple[dict[str, Any], str | None, str | None] | None:
    """Free a counter and, in the same transaction, give it to the first waitlisted session.

    Returns (counter row, released session_id, newly assigned session_id) or None when there
    is no such counter.
    """
    with _immediate() as conn:
        row = conn.execute("SELECT * FROM counters WHERE id = ?", (counter_id,)).fetchone()
        if row is None:
            return None
        released = row["session_id"]
        assigned: str | None = None
        if counter_id > _counter_limit:  # removed from EMERGENCY_COUNTERS: retire it
            conn.execute("DELETE FROM counters WHERE id = ?", (counter_id,))
            return {"id": counter_id, "status": "free", "session_id": None, "assigned_at": None}, released, None
        head = conn.execute("SELECT seq, session_id FROM emergency_waitlist ORDER BY seq LIMIT 1").fetchone()
        if head is not None:
            assigned = head["session_id"]
            conn.execute("DELETE FROM emergency_waitlist WHERE seq = ?", (head["seq"],))
            conn.execute("UPDATE counters SET status = 'busy', session_id = ?, assigned_at = ? WHERE id = ?",
                         (assigned, now, counter_id))
        else:
            conn.execute("UPDATE counters SET status = 'free', session_id = NULL, assigned_at = NULL WHERE id = ?",
                         (counter_id,))
        out = conn.execute("SELECT * FROM counters WHERE id = ?", (counter_id,)).fetchone()
        return dict(out), released, assigned


def list_counters() -> list[dict[str, Any]]:
    with connection() as conn:
        rows = conn.execute("SELECT * FROM counters ORDER BY id").fetchall()
    return [dict(r) for r in rows]


def get_counter(counter_id: int) -> dict[str, Any] | None:
    with connection() as conn:
        row = conn.execute("SELECT * FROM counters WHERE id = ?", (counter_id,)).fetchone()
    return dict(row) if row else None


def list_waitlist() -> list[dict[str, Any]]:
    """FIFO emergency waitlist with 1-based `position`."""
    with connection() as conn:
        rows = conn.execute("SELECT * FROM emergency_waitlist ORDER BY seq").fetchall()
    return [{**dict(r), "position": i} for i, r in enumerate(rows, start=1)]


def emergency_status(session_id: str) -> tuple[int | None, int | None]:
    """(counter, wait_position) this session holds right now; (None, None) once released."""
    with connection() as conn:
        row = conn.execute("SELECT id FROM counters WHERE session_id = ?", (session_id,)).fetchone()
        if row is not None:
            return int(row["id"]), None
        return None, _wait_position(conn, session_id)


# --------------------------------------------------------------------------- patients & tokens


def get_patient_by_mobile(mobile: str) -> dict[str, Any] | None:
    with connection() as conn:
        row = conn.execute("SELECT * FROM patients WHERE mobile = ?", (mobile,)).fetchone()
    return dict(row) if row else None


def get_patient(patient_id: str) -> dict[str, Any] | None:
    with connection() as conn:
        row = conn.execute("SELECT * FROM patients WHERE id = ?", (patient_id,)).fetchone()
    return dict(row) if row else None


def upsert_patient(patient_id: str, mobile: str, name: str | None, created_at: str) -> dict[str, Any]:
    """Create the patient for `mobile`, or update the name of the existing one."""
    with connection() as conn:
        conn.execute(
            "INSERT INTO patients (id, mobile, name, created_at) VALUES (?, ?, ?, ?)"
            " ON CONFLICT(mobile) DO UPDATE SET name = COALESCE(excluded.name, patients.name)",
            (patient_id, mobile, name, created_at),
        )
        row = conn.execute("SELECT * FROM patients WHERE mobile = ?", (mobile,)).fetchone()
    return dict(row)


def add_patient_token(token: str, patient_id: str, created_at: str, expires_at: str) -> None:
    with connection() as conn:
        conn.execute("INSERT INTO patient_tokens (token, patient_id, created_at, expires_at)"
                     " VALUES (?, ?, ?, ?)", (token, patient_id, created_at, expires_at))


def patient_for_token(token: str, now: str) -> dict[str, Any] | None:
    with connection() as conn:
        row = conn.execute(
            "SELECT p.* FROM patient_tokens t JOIN patients p ON p.id = t.patient_id"
            " WHERE t.token = ? AND t.expires_at > ?", (token, now)
        ).fetchone()
    return dict(row) if row else None


def delete_patient_token(token: str) -> None:
    with connection() as conn:
        conn.execute("DELETE FROM patient_tokens WHERE token = ?", (token,))


def add_staff_token(token: str, created_at: str, expires_at: str, role: str = "desk",
                    doctor_id: str | None = None) -> None:
    with connection() as conn:
        conn.execute("DELETE FROM staff_tokens WHERE expires_at <= ?", (created_at,))
        conn.execute("INSERT INTO staff_tokens (token, created_at, expires_at, role, doctor_id)"
                     " VALUES (?, ?, ?, ?, ?)", (token, created_at, expires_at, role, doctor_id))


def staff_for_token(token: str, now: str) -> dict[str, Any] | None:
    """{"role", "doctor_id"} for a live staff token (old role-less tokens are desk)."""
    with connection() as conn:
        row = conn.execute("SELECT role, doctor_id FROM staff_tokens WHERE token = ? AND expires_at > ?",
                           (token, now)).fetchone()
    if row is None:
        return None
    return {"role": row["role"] or "desk", "doctor_id": row["doctor_id"]}


def staff_token_valid(token: str, now: str) -> bool:
    return staff_for_token(token, now) is not None


# --------------------------------------------------------------------------- doctors


def count_doctors() -> int:
    with connection() as conn:
        return int(conn.execute("SELECT COUNT(*) FROM doctors").fetchone()[0])


def insert_doctor(doctor_id: str, name: str, department: str, pin_salt: str, pin_hash: str,
                  created_at: str) -> None:
    with connection() as conn:
        conn.execute("INSERT OR IGNORE INTO doctors (id, name, department, pin_salt, pin_hash, created_at)"
                     " VALUES (?, ?, ?, ?, ?, ?)", (doctor_id, name, department, pin_salt, pin_hash, created_at))


def set_doctor_pin(doctor_id: str, pin_salt: str, pin_hash: str) -> bool:
    with connection() as conn:
        cur = conn.execute("UPDATE doctors SET pin_salt = ?, pin_hash = ? WHERE id = ?",
                           (pin_salt, pin_hash, doctor_id))
    return cur.rowcount > 0


def get_doctor(doctor_id: str) -> dict[str, Any] | None:
    """Full row including `pin_salt` / `pin_hash`: never return it from an API as is."""
    with connection() as conn:
        row = conn.execute("SELECT * FROM doctors WHERE id = ?", (doctor_id,)).fetchone()
    return dict(row) if row else None


def list_doctors() -> list[dict[str, Any]]:
    with connection() as conn:
        rows = conn.execute("SELECT id, name, department FROM doctors ORDER BY created_at, rowid").fetchall()
    return [dict(r) for r in rows]


def link_session_patient(session_id: str, patient_id: str) -> None:
    with connection() as conn:
        conn.execute("UPDATE sessions SET patient_id = ? WHERE id = ?", (patient_id, session_id))


def session_patient_id(session_id: str) -> str | None:
    with connection() as conn:
        row = conn.execute("SELECT patient_id FROM sessions WHERE id = ?", (session_id,)).fetchone()
    return row["patient_id"] if row else None


def list_patient_sessions(patient_id: str, limit: int = 50) -> list[Session]:
    with connection() as conn:
        rows = conn.execute(
            "SELECT data FROM sessions WHERE patient_id = ? ORDER BY created_at DESC, rowid DESC LIMIT ?",
            (patient_id, limit),
        ).fetchall()
    return [Session.model_validate_json(r["data"]) for r in rows]
