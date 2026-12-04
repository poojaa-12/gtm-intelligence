"""Shared database, auth, and response helpers."""

from __future__ import annotations

import os
import time
from datetime import date, datetime
from pathlib import Path

import duckdb
from fastapi import Header, HTTPException

ROOT = Path(__file__).resolve().parents[1]
AS_OF = "2026-12-01"
BOOKINGS_TARGET_CENTS = 5_000_000
SEGMENTS = {"smb", "mid_market", "enterprise"}
CHANNELS = {"organic", "paid_search", "partner", "outbound"}
PLANS = {"starter", "growth", "scale", "none"}
LISTS = {
    "newly_activated": "Activated within 14 days of signup, and the activation timestamp is on or after 2026-11-01.",
    "expansion_potential": "Paid account below the scale plan whose last 30 days of events exceed the prior 30 days by at least 20%.",
    "at_risk_renewals": "Renewal date within 30 days of 2026-12-01 and health score below 60.",
}

_CACHE: dict[str, tuple[float, object]] = {}


def _load_dotenv() -> None:
    path = ROOT / ".env"
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


_load_dotenv()


def duck_path() -> Path:
    configured = os.environ.get("GTM_DUCKDB_PATH", "warehouse/gtm.duckdb")
    path = Path(configured)
    return path if path.is_absolute() else ROOT / path


def ops_path() -> Path:
    configured = os.environ.get("GTM_OPS_DUCKDB_PATH", "warehouse/ops.duckdb")
    path = Path(configured)
    return path if path.is_absolute() else ROOT / path


def require_key(x_api_key: str = Header(default="")) -> None:
    expected = os.environ.get("GTM_API_KEY", "")
    if not expected or x_api_key != expected:
        raise HTTPException(status_code=401, detail="Missing or invalid API key")


def connect():
    return duckdb.connect(str(duck_path()), read_only=True)


def connect_ops():
    path = ops_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(path))
    con.execute(
        """
        create table if not exists proposals (
            proposal_id varchar primary key,
            list_name varchar,
            criteria varchar,
            account_ids varchar,
            status varchar,
            created_at timestamp,
            approved_at timestamp
        )
        """
    )
    return con


def jsonable(value):
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if hasattr(value, "item"):
        return value.item()
    return value


def fetch_all(con, sql: str, params: list | None = None) -> list[dict]:
    cur = con.execute(sql, params or [])
    columns = [d[0] for d in cur.description]
    return [{col: jsonable(val) for col, val in zip(columns, row)} for row in cur.fetchall()]


def fetch_one(con, sql: str, params: list | None = None) -> dict | None:
    rows = fetch_all(con, sql, params)
    return rows[0] if rows else None


def cached(key: str, producer, ttl: float = 60):
    now = time.time()
    hit = _CACHE.get(key)
    if hit and now - hit[0] < ttl:
        return hit[1]
    value = producer()
    _CACHE[key] = (now, value)
    return value


def data_as_of(con) -> str:
    row = fetch_one(
        con,
        "select loaded_at, dbt_finished_at, source_max_timestamp from raw.pipeline_runs limit 1",
    )
    if not row:
        return AS_OF
    return row.get("dbt_finished_at") or row.get("loaded_at") or AS_OF


def check_choice(value: str | None, allowed: set[str], name: str) -> str:
    if value in (None, ""):
        return ""
    if value not in allowed:
        raise HTTPException(status_code=422, detail=f"Invalid {name}")
    return value


def paging(limit: int, offset: int) -> tuple[int, int]:
    if limit < 1 or limit > 100:
        raise HTTPException(status_code=422, detail="limit must be 1..100")
    if offset < 0:
        raise HTTPException(status_code=422, detail="offset must be >= 0")
    return limit, offset
