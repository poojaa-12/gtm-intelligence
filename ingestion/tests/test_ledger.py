from datetime import date

from ingestion.generate_data import build_ledger_rows


def test_ledger_identity_for_new_expand_and_churn():
    changes = [
        {
            "change_id": "chg_000001",
            "change_type": "new",
            "prior_mrr_cents": 0,
            "new_mrr_cents": 4900,
            "effective_date": date(2026, 1, 15),
        },
        {
            "change_id": "chg_000002",
            "change_type": "expansion",
            "prior_mrr_cents": 4900,
            "new_mrr_cents": 14900,
            "effective_date": date(2026, 3, 1),
        },
        {
            "change_id": "chg_000003",
            "change_type": "churn",
            "prior_mrr_cents": 14900,
            "new_mrr_cents": 0,
            "effective_date": date(2026, 5, 20),
        },
    ]
    rows = build_ledger_rows("acc_00001", changes, date(2026, 6, 1))
    by_month = {row["month_start"]: row for row in rows}
    january = by_month[date(2026, 1, 1)]
    assert january["starting_mrr_cents"] == 0
    assert january["new_mrr_cents"] == 4900
    assert january["ending_mrr_cents"] == 4900
    march = by_month[date(2026, 3, 1)]
    assert march["expansion_mrr_cents"] == 10000
    assert march["ending_mrr_cents"] == 14900
    may = by_month[date(2026, 5, 1)]
    assert may["churn_mrr_cents"] == 14900
    assert may["ending_mrr_cents"] == 0
    june = by_month[date(2026, 6, 1)]
    assert june["starting_mrr_cents"] == 0
    assert june["ending_mrr_cents"] == 0
