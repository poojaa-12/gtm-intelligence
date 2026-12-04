"""Insert late events and confirm the 7-day incremental models pick them up."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]
DB = ROOT / "warehouse" / "gtm.duckdb"
LATE = ROOT / "ingestion" / "data" / "events_late.parquet"


def main() -> None:
    con = duckdb.connect(str(DB))
    late_count = con.execute(f"select count(*) from read_parquet('{LATE.as_posix()}')").fetchone()[0]
    con.execute(
        f"delete from raw.events where event_id in (select event_id from read_parquet('{LATE.as_posix()}'))"
    )
    before = con.execute(
        "select coalesce(sum(event_count), 0) from marts.fact_usage_daily where activity_date = date '2026-11-28'"
    ).fetchone()[0]
    con.execute(f"insert into raw.events select * from read_parquet('{LATE.as_posix()}')")
    con.close()
    subprocess.run(
        ["dbt", "run", "--profiles-dir", ".", "--select", "int_deduped_events", "fact_usage_daily"],
        cwd=ROOT / "warehouse",
        check=True,
    )
    con = duckdb.connect(str(DB))
    present = con.execute(
        f"select count(*) from intermediate.int_deduped_events where event_id in (select event_id from read_parquet('{LATE.as_posix()}'))"
    ).fetchone()[0]
    after = con.execute(
        "select coalesce(sum(event_count), 0) from marts.fact_usage_daily where activity_date = date '2026-11-28'"
    ).fetchone()[0]
    con.close()
    if present != late_count or after <= before:
        raise SystemExit(f"late events missing present={present} expected={late_count} before={before} after={after}")
    print({"late_events": int(late_count), "included": int(present), "nov_28_events_before": int(before), "nov_28_events_after": int(after)})


if __name__ == "__main__":
    sys.exit(main())
