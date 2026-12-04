from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query

from api.deps import (
    AS_OF,
    cached,
    check_choice,
    connect,
    data_as_of,
    fetch_all,
    fetch_one,
    paging,
    require_key,
    SEGMENTS,
)

router = APIRouter(dependencies=[Depends(require_key)])


def _parse_date(value: str, name: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=f"Invalid {name}") from exc


def _revenue_payload(start: str, end: str, segment: str) -> dict:
    start_d = _parse_date(start, "start")
    end_d = _parse_date(end, "end")
    if start_d > end_d:
        raise HTTPException(status_code=422, detail="start is after end")
    segment = check_choice(segment, SEGMENTS, "segment")
    con = connect()
    try:
        as_of = data_as_of(con)
        filt = "and (? = '' or a.segment = ?)"
        params = [start, end, segment, segment]
        trend = fetch_all(
            con,
            f"""
            select r.month_start,
                   sum(r.ending_mrr_cents)::bigint as mrr_cents,
                   sum(r.new_mrr_cents)::bigint as new_mrr_cents,
                   sum(r.expansion_mrr_cents)::bigint as expansion_mrr_cents,
                   sum(r.churn_mrr_cents)::bigint as churn_mrr_cents,
                   sum(r.contraction_mrr_cents)::bigint as contraction_mrr_cents,
                   sum(r.reactivation_mrr_cents)::bigint as reactivation_mrr_cents,
                   sum(r.starting_mrr_cents)::bigint as starting_mrr_cents,
                   count(*) filter (where r.new_mrr_cents > 0)::bigint as new_customers
            from marts.fact_revenue_monthly r
            join marts.dim_accounts a on a.account_id = r.account_id
            where r.month_start between ? and ?
            {filt}
            group by 1
            order by 1
            """,
            params,
        )
        if not trend:
            raise HTTPException(status_code=404, detail="No revenue rows in range")
        current = trend[-1]
        previous = trend[-2] if len(trend) > 1 else None
        activation = fetch_one(
            con,
            f"""
            select sum(activated_accounts)::double / nullif(sum(signup_accounts), 0) as activation_rate
            from marts.mart_activation_funnel
            where cohort_month = ?
            {filt.replace('a.segment', 'segment')}
            """,
            [current["month_start"], segment, segment],
        )
        prior_activation = None
        if previous:
            prior_activation = fetch_one(
                con,
                f"""
                select sum(activated_accounts)::double / nullif(sum(signup_accounts), 0) as activation_rate
                from marts.mart_activation_funnel
                where cohort_month = ?
                {filt.replace('a.segment', 'segment')}
                """,
                [previous["month_start"], segment, segment],
            )
        at_risk = fetch_one(
            con,
            f"""
            select count(*)::bigint as at_risk
            from marts.mart_customer_health h
            join marts.dim_accounts a on a.account_id = h.account_id
            where h.health_score < 60
            {filt}
            """,
            [segment, segment],
        )
        starting = current["starting_mrr_cents"] or 0
        nrr = None
        if starting:
            nrr = (
                starting
                - current["churn_mrr_cents"]
                - current["contraction_mrr_cents"]
                + current["expansion_mrr_cents"]
            ) / starting

        def pct(now, then):
            if then in (None, 0) or now is None:
                return None
            return (now - then) / then

        prev_mrr = previous["mrr_cents"] if previous else None
        prev_nrr = None
        if previous and previous["starting_mrr_cents"]:
            prev_nrr = (
                previous["starting_mrr_cents"]
                - previous["churn_mrr_cents"]
                - previous["contraction_mrr_cents"]
                + previous["expansion_mrr_cents"]
            ) / previous["starting_mrr_cents"]
        return {
            "data_as_of": as_of,
            "reporting_as_of": AS_OF,
            "segment": segment or "all",
            "start": start,
            "end": end,
            "current": {
                "month_start": current["month_start"],
                "mrr_cents": current["mrr_cents"],
                "arr_cents": current["mrr_cents"] * 12,
                "new_mrr_cents": current["new_mrr_cents"],
                "expansion_mrr_cents": current["expansion_mrr_cents"],
                "churn_mrr_cents": current["churn_mrr_cents"],
                "contraction_mrr_cents": current["contraction_mrr_cents"],
                "new_customers": current["new_customers"],
                "nrr": nrr,
                "activation_rate": activation["activation_rate"] if activation else None,
            },
            "previous": None
            if not previous
            else {
                "month_start": previous["month_start"],
                "mrr_cents": previous["mrr_cents"],
                "nrr": prev_nrr,
                "activation_rate": prior_activation["activation_rate"] if prior_activation else None,
            },
            "deltas": {
                "mrr_pct": pct(current["mrr_cents"], prev_mrr),
                "nrr_pp": None if nrr is None or prev_nrr is None else nrr - prev_nrr,
                "activation_pp": None
                if not activation or not prior_activation or activation["activation_rate"] is None or prior_activation["activation_rate"] is None
                else activation["activation_rate"] - prior_activation["activation_rate"],
            },
            "at_risk_accounts": at_risk["at_risk"] if at_risk else 0,
            "trend": trend,
        }
    finally:
        con.close()


@router.get("/revenue")
def revenue(
    start: str = Query(default="2026-07-01"),
    end: str = Query(default=AS_OF),
    segment: str = Query(default=""),
):
    key = f"revenue:{start}:{end}:{segment}"
    return cached(key, lambda: _revenue_payload(start, end, segment))


@router.get("/revenue/movements")
def movements(
    month: str = Query(default="2026-11-01"),
    segment: str = Query(default=""),
    limit: int = 25,
    offset: int = 0,
):
    month_d = _parse_date(month, "month")
    segment = check_choice(segment, SEGMENTS, "segment")
    limit, offset = paging(limit, offset)
    con = connect()
    try:
        rows = fetch_all(
            con,
            """
            select r.account_id, a.account_name, a.segment, a.plan,
                   r.starting_mrr_cents, r.new_mrr_cents, r.expansion_mrr_cents,
                   r.contraction_mrr_cents, r.churn_mrr_cents, r.reactivation_mrr_cents,
                   r.ending_mrr_cents
            from marts.fact_revenue_monthly r
            join marts.dim_accounts a on a.account_id = r.account_id
            where r.month_start = ?
              and (? = '' or a.segment = ?)
            order by r.ending_mrr_cents desc
            limit ? offset ?
            """,
            [month_d.isoformat(), segment, segment, limit, offset],
        )
        return {"data_as_of": data_as_of(con), "month": month, "rows": rows, "limit": limit, "offset": offset}
    finally:
        con.close()
