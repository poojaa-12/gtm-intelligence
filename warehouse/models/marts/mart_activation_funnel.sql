select
    date_trunc('month', signup_at)::date as cohort_month,
    segment,
    acquisition_channel,
    plan,
    count(*)::bigint as signup_accounts,
    count(*) filter (where activated_within_14d)::bigint as activated_accounts,
    count(*) filter (where activated_within_14d)::double
        / nullif(count(*), 0) as activation_rate
from {{ ref('dim_accounts') }}
group by 1, 2, 3, 4
