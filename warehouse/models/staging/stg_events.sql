select
    event_id,
    user_id,
    account_id,
    event_type,
    occurred_at,
    ingested_at
from {{ source('gtm_raw', 'events') }}
