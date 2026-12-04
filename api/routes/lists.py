import csv
import io

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from api.deps import LISTS, connect, data_as_of, fetch_all, require_key

router = APIRouter(dependencies=[Depends(require_key)])


QUERIES = {
    "newly_activated": """
        select account_id, account_name, segment, plan, owner_name,
               current_mrr_cents, activated_at, renewal_date
        from marts.dim_accounts
        where activated_within_14d
          and cast(activated_at as date) >= date '2026-11-01'
        order by activated_at desc
        limit 200
    """,
    "expansion_potential": """
        select h.account_id, h.account_name, h.segment, h.plan, h.owner_name,
               h.current_mrr_cents, h.events_last_30, h.events_prior_30, h.renewal_date
        from marts.mart_customer_health h
        where h.current_mrr_cents > 0
          and h.plan <> 'scale'
          and h.events_prior_30 > 0
          and h.events_last_30 >= h.events_prior_30 * 1.2
        order by h.current_mrr_cents desc
        limit 200
    """,
    "at_risk_renewals": """
        select account_id, account_name, segment, plan, owner_name,
               current_mrr_cents, renewal_date, health_score, suggested_action
        from marts.mart_customer_health
        where renewal_soon and health_score < 60
        order by health_score asc, current_mrr_cents desc
        limit 200
    """,
}


def _rows(name: str) -> tuple[list[dict], str]:
    if name not in LISTS:
        raise HTTPException(status_code=404, detail="Unknown list")
    con = connect()
    try:
        return fetch_all(con, QUERIES[name]), data_as_of(con)
    finally:
        con.close()


@router.get("/lists/{name}")
def get_list(name: str):
    rows, as_of = _rows(name)
    return {"data_as_of": as_of, "name": name, "criteria": LISTS[name], "rows": rows}


@router.post("/lists/{name}/export")
def export_list(name: str):
    rows, _as_of = _rows(name)
    buffer = io.StringIO()
    fieldnames = list(rows[0].keys()) if rows else ["account_id"]
    writer = csv.DictWriter(buffer, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)
    buffer.seek(0)
    return StreamingResponse(
        iter([buffer.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{name}.csv"'},
    )
