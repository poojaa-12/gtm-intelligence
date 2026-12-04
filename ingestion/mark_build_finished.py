"""Stamp the latest pipeline run after dbt build."""

from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = Path(os.environ.get("GTM_DUCKDB_PATH", ROOT / "warehouse" / "gtm.duckdb"))


def main() -> None:
    con = duckdb.connect(str(DB_PATH))
    con.execute(
        """
        update raw.pipeline_runs
        set dbt_finished_at = ?, status = 'succeeded'
        """,
        [datetime.now(timezone.utc)],
    )
    con.close()


if __name__ == "__main__":
    main()
