select
    opportunity_id,
    account_id,
    stage,
    amount_cents,
    created_at,
    close_date,
    owner_name,
    acquisition_channel
from {{ source('gtm_raw', 'opportunities') }}
