"""Inject one extra duplicate invoice, expect the manifest test to fail, then remove it."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]
DB = ROOT / "warehouse" / "gtm.duckdb"
TEST = "assert_duplicate_invoices_match_manifest"


def dbt_test() -> int:
    completed = subprocess.run(
        ["dbt", "test", "--profiles-dir", ".", "--select", TEST],
        cwd=ROOT / "warehouse",
    )
    return completed.returncode


def main() -> None:
    baseline = dbt_test()
    if baseline != 0:
        raise SystemExit("baseline duplicate-invoice test was already failing")
    con = duckdb.connect(str(DB))
    con.execute(
        """
        insert into raw.invoices
        select invoice_id, subscription_id, account_id, -999999999, billing_period_start,
               billing_period_end, status, is_refund, is_orphan
        from raw.invoices
        limit 1
        """
    )
    con.close()
    injected = dbt_test()
    con = duckdb.connect(str(DB))
    con.execute("delete from raw.invoices where amount_cents = -999999999")
    con.close()
    restored = dbt_test()
    if injected == 0 or restored != 0:
        raise SystemExit(f"inject={injected} restored={restored}")
    print({"baseline": "pass", "after_inject": "fail", "after_delete": "pass"})


if __name__ == "__main__":
    sys.exit(main())
