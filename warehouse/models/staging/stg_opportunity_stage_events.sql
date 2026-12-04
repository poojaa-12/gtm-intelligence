select
    stage_event_id,
    opportunity_id,
    account_id,
    stage,
    changed_at
from {{ source('gtm_raw', 'opportunity_stage_events') }}
