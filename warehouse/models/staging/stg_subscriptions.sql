select
    subscription_id,
    account_id,
    status,
    plan,
    billing_interval,
    start_date,
    end_date,
    renewal_date,
    mrr_cents
from {{ source('gtm_raw', 'subscriptions') }}
