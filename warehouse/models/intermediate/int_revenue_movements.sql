with changes as (
    select
        account_id,
        change_id,
        change_type,
        prior_mrr_cents,
        new_mrr_cents,
        cast(effective_date as date) as effective_date
    from {{ ref('stg_subscription_changes') }}
),
bounds as (
    select
        account_id,
        min(date_trunc('month', effective_date))::date as first_month
    from changes
    group by 1
),
months as (
    select cast(month_start as date) as month_start
    from (
        values
            ('2025-06-01'),
            ('2025-07-01'),
            ('2025-08-01'),
            ('2025-09-01'),
            ('2025-10-01'),
            ('2025-11-01'),
            ('2025-12-01'),
            ('2026-01-01'),
            ('2026-02-01'),
            ('2026-03-01'),
            ('2026-04-01'),
            ('2026-05-01'),
            ('2026-06-01'),
            ('2026-07-01'),
            ('2026-08-01'),
            ('2026-09-01'),
            ('2026-10-01'),
            ('2026-11-01'),
            ('2026-12-01')
    ) as t(month_start)
),
spine as (
    select
        b.account_id,
        m.month_start,
        (m.month_start + interval '1 month')::date as next_month
    from bounds as b
    inner join months as m
        on m.month_start >= b.first_month
        and m.month_start <= cast('{{ var("as_of_date") }}' as date)
),
movements as (
    select
        account_id,
        date_trunc('month', effective_date)::date as month_start,
        sum(case when change_type = 'new' then new_mrr_cents else 0 end)::bigint as new_mrr_cents,
        sum(case when change_type = 'reactivation' then new_mrr_cents else 0 end)::bigint as reactivation_mrr_cents,
        sum(case when change_type = 'expansion' then new_mrr_cents - prior_mrr_cents else 0 end)::bigint as expansion_mrr_cents,
        sum(case when change_type = 'contraction' then prior_mrr_cents - new_mrr_cents else 0 end)::bigint as contraction_mrr_cents,
        sum(case when change_type = 'churn' then prior_mrr_cents else 0 end)::bigint as churn_mrr_cents
    from changes
    group by 1, 2
),
ending as (
    select
        s.account_id,
        s.month_start,
        c.new_mrr_cents as ending_mrr_cents
    from spine as s
    inner join changes as c
        on c.account_id = s.account_id
        and c.effective_date < s.next_month
    qualify row_number() over (
        partition by s.account_id, s.month_start
        order by c.effective_date desc, c.change_id desc
    ) = 1
),
joined as (
    select
        s.account_id,
        s.month_start,
        coalesce(mv.new_mrr_cents, 0)::bigint as new_mrr_cents,
        coalesce(mv.expansion_mrr_cents, 0)::bigint as expansion_mrr_cents,
        coalesce(mv.contraction_mrr_cents, 0)::bigint as contraction_mrr_cents,
        coalesce(mv.churn_mrr_cents, 0)::bigint as churn_mrr_cents,
        coalesce(mv.reactivation_mrr_cents, 0)::bigint as reactivation_mrr_cents,
        coalesce(e.ending_mrr_cents, 0)::bigint as ending_mrr_cents
    from spine as s
    left join ending as e
        on s.account_id = e.account_id
        and s.month_start = e.month_start
    left join movements as mv
        on s.account_id = mv.account_id
        and s.month_start = mv.month_start
)

select
    account_id,
    month_start,
    coalesce(
        lag(ending_mrr_cents) over (partition by account_id order by month_start),
        0
    )::bigint as starting_mrr_cents,
    new_mrr_cents,
    expansion_mrr_cents,
    contraction_mrr_cents,
    churn_mrr_cents,
    reactivation_mrr_cents,
    ending_mrr_cents
from joined
