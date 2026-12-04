from fastapi import APIRouter, Depends, Query

from api.deps import SEGMENTS, check_choice, connect, data_as_of, fetch_all, paging, require_key

router = APIRouter(dependencies=[Depends(require_key)])


@router.get("/health/accounts")
def health_accounts(
    segment: str = Query(default=""),
    max_score: int = Query(default=100),
    limit: int = 25,
    offset: int = 0,
):
    segment = check_choice(segment, SEGMENTS, "segment")
    limit, offset = paging(limit, offset)
    con = connect()
    try:
        rows = fetch_all(
            con,
            """
            select account_id, account_name, owner_name, segment, plan, current_mrr_cents,
                   renewal_date, health_score, days_inactive, events_last_30, events_prior_30,
                   usage_declining, renewal_soon, failed_payment, suggested_action
            from marts.mart_customer_health
            where health_score <= ?
              and (? = '' or segment = ?)
            order by health_score asc, current_mrr_cents desc
            limit ? offset ?
            """,
            [max_score, segment, segment, limit, offset],
        )
        return {"data_as_of": data_as_of(con), "rows": rows, "limit": limit, "offset": offset}
    finally:
        con.close()
