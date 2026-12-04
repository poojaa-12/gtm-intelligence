with cmp as (
    select
        coalesce(a.account_id, e.account_id) as account_id,
        coalesce(a.month_start, cast(e.month_start as date)) as month_start,
        a.ending_mrr_cents as actual_ending,
        e.ending_mrr_cents as expected_ending
    from {{ ref('fact_revenue_monthly') }} as a
    full outer join {{ source('gtm_raw', 'expected_revenue_monthly') }} as e
        on a.account_id = e.account_id
        and a.month_start = cast(e.month_start as date)
),
stats as (
    select
        count(*) as total_rows,
        count(*) filter (
            where actual_ending is not distinct from expected_ending
        ) as matched_rows
    from cmp
)
select
    total_rows,
    matched_rows,
    matched_rows * 1.0 / nullif(total_rows, 0) as agreement
from stats
where matched_rows * 1.0 / nullif(total_rows, 0) < 0.999
