select
    subscription_id,
    account_id,
    status,
    plan,
    billing_interval,
    start_date,
    end_date,
    renewal_date,
    mrr_cents,
    lead(start_date) over (
        partition by account_id
        order by start_date, subscription_id
    ) as next_start_date
from {{ ref('stg_subscriptions') }}
