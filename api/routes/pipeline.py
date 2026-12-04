import json

from fastapi import APIRouter, Depends

from api.deps import ROOT, cached, connect, data_as_of, fetch_one, require_key

router = APIRouter(dependencies=[Depends(require_key)])


def _failing_tests() -> list[str]:
    path = ROOT / "warehouse" / "target" / "run_results.json"
    if not path.exists():
        return []
    payload = json.loads(path.read_text())
    names = []
    for result in payload.get("results", []):
        if result.get("status") in {"fail", "error"}:
            names.append(result.get("unique_id", "unknown"))
    return names


@router.get("/pipeline/health")
def pipeline_health():
    def produce():
        con = connect()
        try:
            run = fetch_one(
                con,
                """
                select source_max_timestamp, loaded_at, dbt_finished_at, status
                from raw.pipeline_runs
                limit 1
                """,
            )
            duplicates = fetch_one(
                con,
                """
                with actual as (
                    select count(*) - count(distinct event_id) as extra_rows
                    from raw.events
                ),
                expected as (
                    select cast(value as bigint) as extra_rows
                    from raw.manifest_metrics
                    where key = 'events_duplicate_rows'
                )
                select actual.extra_rows as duplicate_event_rows,
                       expected.extra_rows as expected_duplicate_event_rows
                from actual cross join expected
                """,
            )
            invoices = fetch_one(
                con,
                """
                with actual as (
                    select count(*) - count(distinct invoice_id) as extra_rows
                    from raw.invoices
                ),
                expected as (
                    select cast(value as bigint) as extra_rows
                    from raw.manifest_metrics
                    where key = 'invoice_duplicate_extra_rows'
                )
                select actual.extra_rows as duplicate_invoice_rows, expected.extra_rows as expected_duplicate_invoice_rows
                from actual cross join expected
                """,
            )
            orphans = fetch_one(
                con,
                """
                select count(*)::bigint as orphan_invoices
                from raw.invoices i
                where not exists (
                    select 1 from raw.subscriptions s
                    where s.subscription_id = i.subscription_id
                )
                """,
            )
            recon = fetch_one(
                con,
                """
                with cmp as (
                    select a.ending_mrr_cents as actual_ending, e.ending_mrr_cents as expected_ending
                    from marts.fact_revenue_monthly a
                    full outer join raw.expected_revenue_monthly e
                      on a.account_id = e.account_id
                     and a.month_start = cast(e.month_start as date)
                )
                select count(*)::bigint as total_rows,
                       count(*) filter (where actual_ending is not distinct from expected_ending)::bigint as matched_rows
                from cmp
                """,
            )
            agreement = None
            if recon and recon["total_rows"]:
                agreement = recon["matched_rows"] / recon["total_rows"]
            failing = _failing_tests()
            return {
                "data_as_of": data_as_of(con),
                "run": run,
                "duplicate_event_rows": duplicates["duplicate_event_rows"] if duplicates else None,
                "expected_duplicate_event_rows": duplicates["expected_duplicate_event_rows"] if duplicates else None,
                "duplicate_invoice_rows": invoices["duplicate_invoice_rows"] if invoices else None,
                "expected_duplicate_invoice_rows": invoices["expected_duplicate_invoice_rows"] if invoices else None,
                "orphan_invoices": orphans["orphan_invoices"] if orphans else None,
                "reconciliation": {
                    "matched_rows": recon["matched_rows"] if recon else 0,
                    "total_rows": recon["total_rows"] if recon else 0,
                    "agreement": agreement,
                    "target": 0.999,
                },
                "failing_tests": failing,
                "trustworthy": agreement is not None and agreement >= 0.999 and not failing,
            }
        finally:
            con.close()

    return cached("pipeline-health", produce, ttl=30)
