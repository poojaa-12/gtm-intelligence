select
    change_id,
    subscription_id,
    account_id,
    change_type,
    prior_mrr_cents,
    new_mrr_cents,
    prior_plan,
    new_plan,
    effective_date
from {{ source('gtm_raw', 'subscription_changes') }}
