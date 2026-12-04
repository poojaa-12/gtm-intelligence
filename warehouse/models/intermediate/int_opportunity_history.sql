select
    stage_event_id,
    opportunity_id,
    account_id,
    stage,
    changed_at
from {{ ref('stg_opportunity_stage_events') }}
