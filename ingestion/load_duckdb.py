"""Load generated parquet into warehouse/gtm.duckdb schema raw."""

from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "ingestion" / "data"
DB_PATH = Path(os.environ.get("GTM_DUCKDB_PATH", ROOT / "warehouse" / "gtm.duckdb"))

TABLES = (
    "accounts",
    "users",
    "events",
    "opportunities",
    "opportunity_stage_events",
    "subscriptions",
    "subscription_changes",
    "invoices",
    "expected_revenue_monthly",
    "web_visits",
    "manifest_metrics",
)


def load(replay_events: bool = False) -> None:
    if not (DATA / "accounts.parquet").exists():
        raise SystemExit("Run python -m ingestion.generate_data first")
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB_PATH))
    con.execute("create schema if not exists raw")
    for name in TABLES:
        path = (DATA / f"{name}.parquet").as_posix()
        con.execute(f"create or replace table raw.{name} as select * from read_parquet('{path}')")
    if replay_events:
        path = (DATA / "events.parquet").as_posix()
        con.execute(f"insert into raw.events select * from read_parquet('{path}')")
    loaded_at = datetime.now(timezone.utc)
    source_max = con.execute("select max(ingested_at) from raw.events").fetchone()[0]
    con.execute(
        """
        create table if not exists raw.pipeline_runs (
            run_id varchar,
            source_max_timestamp timestamp,
            loaded_at timestamp,
            dbt_finished_at timestamp,
            status varchar
        )
        """
    )
    con.execute("delete from raw.pipeline_runs")
    con.execute(
        "insert into raw.pipeline_runs values (?, ?, ?, null, 'loaded')",
        [loaded_at.strftime("%Y%m%dT%H%M%SZ"), source_max, loaded_at],
    )
    counts = {
        name: con.execute(f"select count(*) from raw.{name}").fetchone()[0] for name in TABLES
    }
    con.close()
    print(counts)


if __name__ == "__main__":
    load(replay_events=os.environ.get("GTM_REPLAY") == "1")
