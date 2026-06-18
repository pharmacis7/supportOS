"""SQLite event log (append-only ticket audit trail).

Uses thread-local connections + WAL mode so FastAPI's thread pool can write
events while the dashboard reads metrics, without "database is locked" errors.
"""
import sqlite3
import threading

from .config import settings

_local = threading.local()


def _conn() -> sqlite3.Connection:
    c = getattr(_local, "conn", None)
    if c is None:
        c = sqlite3.connect(settings.db_path, check_same_thread=False)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA journal_mode=WAL")
        c.execute("PRAGMA busy_timeout=5000")
        c.execute(
            """CREATE TABLE IF NOT EXISTS events (
                ticket_id        TEXT,
                ts               TEXT,
                route            TEXT,
                reason           TEXT,
                answer           TEXT,
                cost_usd         REAL,
                tier_costs       TEXT,
                tiers            TEXT,
                intent           TEXT,
                confidence       REAL,
                human_cost_saved REAL
            )"""
        )
        _local.conn = c
    return c


def log_event(event: dict) -> None:
    _conn().execute(
        """INSERT INTO events
           (ticket_id, ts, route, reason, answer, cost_usd,
            tier_costs, tiers, intent, confidence, human_cost_saved)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            event["ticket_id"], event["ts"], event["route"], event["reason"],
            event["answer"], event["cost_usd"], event["tier_costs_json"],
            event["tiers"], event["intent"], event["confidence"],
            event["human_cost_saved"],
        ),
    )
    _conn().commit()


def all_rows() -> list[dict]:
    cur = _conn().execute("SELECT * FROM events ORDER BY ts")
    return [dict(r) for r in cur.fetchall()]


def rows_where(where: str, params: tuple) -> list[dict]:
    cur = _conn().execute(f"SELECT * FROM events WHERE {where}", params)
    return [dict(r) for r in cur.fetchall()]
