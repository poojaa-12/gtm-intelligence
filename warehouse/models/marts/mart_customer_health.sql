with as_of as (
    select cast('{{ var("as_of_date") }}' as date) as as_of_date
),
usage as (
    select
        u.account_id,
        sum(case
            when u.activity_date between date '2026-11-02' and date '2026-12-01' then u.event_count
            else 0
        end)::bigint as events_last_30,
        sum(case
            when u.activity_date between date '2026-10-03' and date '2026-11-01' then u.event_count
            else 0
        end)::bigint as events_prior_30
    from {{ ref('fact_usage_daily') }} as u
    group by 1
),
failed as (
    select distinct account_id
    from {{ ref('int_deduped_invoices') }}
    where status = 'failed'
        and billing_period_start >= date '2026-10-02'
),
scored as (
    select
        a.account_id,
        a.account_name,
        a.owner_name,
        a.segment,
        a.plan,
        a.current_mrr_cents,
        a.renewal_date,
        a.last_activity_at,
        date_diff('day', cast(a.last_activity_at as date), (select as_of_date from as_of)) as days_inactive,
        coalesce(u.events_last_30, 0) as events_last_30,
        coalesce(u.events_prior_30, 0) as events_prior_30,
        coalesce(u.events_prior_30, 0) > 0
            and coalesce(u.events_last_30, 0) < coalesce(u.events_prior_30, 0) * 0.7 as usage_declining,
        a.renewal_date is not null
            and a.renewal_date <= (select as_of_date from as_of) + interval '30 days'
            and a.renewal_date >= (select as_of_date from as_of) as renewal_soon,
        f.account_id is not null as failed_payment
    from {{ ref('dim_accounts') }} as a
    left join usage as u
        on a.account_id = u.account_id
    left join failed as f
        on a.account_id = f.account_id
)

select
    account_id,
    account_name,
    owner_name,
    segment,
    plan,
    current_mrr_cents,
    renewal_date,
    last_activity_at,
    days_inactive,
    events_last_30,
    events_prior_30,
    usage_declining,
    renewal_soon,
    failed_payment,
    greatest(
        0,
        100
        - case when days_inactive > 21 then 30 else 0 end
        - case when days_inactive > 45 then 10 else 0 end
        - case when usage_declining then 25 else 0 end
        - case when renewal_soon then 15 else 0 end
        - case when failed_payment then 20 else 0 end
    )::integer as health_score,
    case
        when failed_payment then 'Resolve the failed payment before renewal.'
        when usage_declining and renewal_soon then 'Schedule a renewal review. Usage is down.'
        when days_inactive > 21 then 'Re-engage. No product activity in 21 days.'
        else 'No immediate action.'
    end as suggested_action
from scored
