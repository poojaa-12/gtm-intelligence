from fastapi import APIRouter, Depends, HTTPException, Query

from api.deps import check_choice, connect, data_as_of, fetch_all, fetch_one, paging, require_key, SEGMENTS

router = APIRouter(dependencies=[Depends(require_key)])


@router.get("/accounts")
def list_accounts(
    segment: str = Query(default=""),
    q: str = Query(default=""),
    limit: int = 25,
    offset: int = 0,
):
    segment = check_choice(segment, SEGMENTS, "segment")
    if len(q) > 80:
        raise HTTPException(status_code=422, detail="q is too long")
    limit, offset = paging(limit, offset)
    con = connect()
    try:
        rows = fetch_all(
            con,
            """
            select account_id, account_name, segment, plan, owner_name,
                   current_mrr_cents, renewal_date, last_activity_at, activated_within_14d
            from marts.dim_accounts
            where (? = '' or segment = ?)
              and (? = '' or account_name ilike '%' || ? || '%' or account_id = ?)
            order by current_mrr_cents desc
            limit ? offset ?
            """,
            [segment, segment, q, q, q, limit, offset],
        )
        return {"data_as_of": data_as_of(con), "rows": rows, "limit": limit, "offset": offset}
    finally:
        con.close()


@router.get("/accounts/{account_id}")
def account(account_id: str):
    if not account_id.startswith("acc_"):
        raise HTTPException(status_code=422, detail="Invalid account id")
    con = connect()
    try:
        row = fetch_one(
            con,
            """
            select a.*, h.health_score, h.suggested_action, h.usage_declining,
                   h.renewal_soon, h.failed_payment, h.days_inactive,
                   h.events_last_30, h.events_prior_30
            from marts.dim_accounts a
            left join marts.mart_customer_health h on h.account_id = a.account_id
            where a.account_id = ?
            """,
            [account_id],
        )
        if not row:
            raise HTTPException(status_code=404, detail="Account not found")
        row["data_as_of"] = data_as_of(con)
        return row
    finally:
        con.close()


@router.get("/accounts/{account_id}/events")
def account_events(account_id: str, limit: int = 25, offset: int = 0):
    if not account_id.startswith("acc_"):
        raise HTTPException(status_code=422, detail="Invalid account id")
    limit, offset = paging(limit, offset)
    con = connect()
    try:
        rows = fetch_all(
            con,
            """
            select event_id, user_id, account_id, event_type, occurred_at
            from intermediate.int_deduped_events
            where account_id = ?
            order by occurred_at desc
            limit ? offset ?
            """,
            [account_id, limit, offset],
        )
        return {"data_as_of": data_as_of(con), "account_id": account_id, "rows": rows}
    finally:
        con.close()


@router.get("/accounts/{account_id}/invoices")
def account_invoices(account_id: str, limit: int = 25, offset: int = 0):
    if not account_id.startswith("acc_"):
        raise HTTPException(status_code=422, detail="Invalid account id")
    limit, offset = paging(limit, offset)
    con = connect()
    try:
        rows = fetch_all(
            con,
            """
            select invoice_id, subscription_id, account_id, amount_cents,
                   billing_period_start, billing_period_end, status, is_refund, is_orphan
            from intermediate.int_deduped_invoices
            where account_id = ?
            order by billing_period_start desc
            limit ? offset ?
            """,
            [account_id, limit, offset],
        )
        return {"data_as_of": data_as_of(con), "account_id": account_id, "rows": rows}
    finally:
        con.close()
