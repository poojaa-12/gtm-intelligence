"""Replay the event batch and assert the deduped facts do not grow."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]
DB = ROOT / "warehouse" / "gtm.duckdb"
EVENTS = ROOT / "ingestion" / "data" / "events.parquet"


def counts(con: duckdb.DuckDBPyConnection) -> tuple[int, int]:
    events = con.execute("select count(*) from intermediate.int_deduped_events").fetchone()[0]
    facts = con.execute("select count(*) from marts.fact_usage_daily").fetchone()[0]
    return int(events), int(facts)


def main() -> None:
    con = duckdb.connect(str(DB))
    before = counts(con)
    con.execute(f"insert into raw.events select * from read_parquet('{EVENTS.as_posix()}')")
    con.close()
    subprocess.run(
        ["dbt", "run", "--profiles-dir", ".", "--select", "int_deduped_events", "fact_usage_daily"],
        cwd=ROOT / "warehouse",
        check=True,
    )
    con = duckdb.connect(str(DB))
    after = counts(con)
    con.execute(f"create or replace table raw.events as select * from read_parquet('{EVENTS.as_posix()}')")
    con.close()
    if before != after:
        raise SystemExit(f"replay changed facts: before={before} after={after}")
    print({"before": before, "after": after, "extra_fact_rows": 0})


if __name__ == "__main__":
    sys.exit(main())
