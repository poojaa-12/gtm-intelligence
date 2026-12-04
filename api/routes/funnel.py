from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query

from api.deps import (
    AS_OF,
    CHANNELS,
    PLANS,
    SEGMENTS,
    cached,
    check_choice,
    connect,
    data_as_of,
    fetch_all,
    fetch_one,
    paging,
    require_key,
)

router = APIRouter(dependencies=[Depends(require_key)])


def _day(value: str, name: str) -> str:
    try:
        date.fromisoformat(value)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=f"Invalid {name}") from exc
    return value


@router.get("/funnel")
def funnel(
    start: str = Query(default="2026-07-01"),
    end: str = Query(default=AS_OF),
    segment: str = Query(default=""),
    channel: str = Query(default=""),
    plan: str = Query(default=""),
):
    start = _day(start, "start")
    end = _day(end, "end")
    segment = check_choice(segment, SEGMENTS, "segment")
    channel = check_choice(channel, CHANNELS, "channel")
    plan = check_choice(plan, PLANS, "plan")

    def produce():
        con = connect()
        try:
            visitors = fetch_one(
                con,
                """
                select coalesce(sum(visitors), 0)::bigint as visitors
                from staging.stg_web_visits
                where month_start between ? and ?
                  and (? = '' or acquisition_channel = ?)
                """,
                [start, end, channel, channel],
            )
            signups = fetch_one(
                con,
                """
                select count(*)::bigint as signups,
                       count(*) filter (where activated_within_14d)::bigint as activated
                from marts.dim_accounts
                where cast(signup_at as date) between ? and ?
                  and (? = '' or segment = ?)
                  and (? = '' or acquisition_channel = ?)
                  and (? = '' or plan = ?)
                """,
                [start, end, segment, segment, channel, channel, plan, plan],
            )
            opps = fetch_one(
                con,
                """
                select count(*)::bigint as opportunities,
                       count(*) filter (where stage <> 'prospect')::bigint as qualified,
                       count(*) filter (where is_closed)::bigint as closed,
                       count(*) filter (where is_won)::bigint as closed_won
                from marts.fact_opportunities o
                join marts.dim_accounts a on a.account_id = o.account_id
                where cast(o.created_at as date) between ? and ?
                  and (? = '' or a.segment = ?)
                  and (? = '' or o.acquisition_channel = ?)
                  and (? = '' or a.plan = ?)
                """,
                [start, end, segment, segment, channel, channel, plan, plan],
            )
            closed = opps["closed"] or 0
            return {
                "data_as_of": data_as_of(con),
                "filters": {"start": start, "end": end, "segment": segment or "all", "channel": channel or "all", "plan": plan or "all"},
                "stages": [
                    {"name": "visitors", "count": visitors["visitors"], "note": "Channel traffic. Not split by segment or plan."},
                    {"name": "signups", "count": signups["signups"]},
                    {"name": "activated", "count": signups["activated"]},
                    {"name": "qualified", "count": opps["qualified"]},
                    {"name": "opportunities", "count": opps["opportunities"]},
                    {"name": "closed_won", "count": opps["closed_won"]},
                ],
                "win_rate": None if closed == 0 else opps["closed_won"] / closed,
            }
        finally:
            con.close()

    return cached(f"funnel:{start}:{end}:{segment}:{channel}:{plan}", produce)


@router.get("/funnel/opportunities")
def funnel_opportunities(
    start: str = Query(default="2026-07-01"),
    end: str = Query(default=AS_OF),
    segment: str = Query(default=""),
    channel: str = Query(default=""),
    stage: str = Query(default=""),
    limit: int = 25,
    offset: int = 0,
):
    start = _day(start, "start")
    end = _day(end, "end")
    segment = check_choice(segment, SEGMENTS, "segment")
    channel = check_choice(channel, CHANNELS, "channel")
    allowed_stages = {"prospect", "qualified", "meeting", "proposal", "closed_won", "closed_lost"}
    stage = check_choice(stage, allowed_stages, "stage")
    limit, offset = paging(limit, offset)
    con = connect()
    try:
        rows = fetch_all(
            con,
            """
            select o.opportunity_id, o.account_id, a.account_name, a.segment, o.stage,
                   o.amount_cents, o.created_at, o.close_date, o.owner_name, o.acquisition_channel
            from marts.fact_opportunities o
            join marts.dim_accounts a on a.account_id = o.account_id
            where cast(o.created_at as date) between ? and ?
              and (? = '' or a.segment = ?)
              and (? = '' or o.acquisition_channel = ?)
              and (? = '' or o.stage = ?)
            order by o.amount_cents desc
            limit ? offset ?
            """,
            [start, end, segment, segment, channel, channel, stage, stage, limit, offset],
        )
        return {"data_as_of": data_as_of(con), "rows": rows, "limit": limit, "offset": offset}
    finally:
        con.close()
