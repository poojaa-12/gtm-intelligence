with bounds as (
    select
        opportunity_id,
        min(changed_at) as first_stage_at,
        max(changed_at) as last_stage_at,
        count(*) as stage_events
    from {{ ref('int_opportunity_history') }}
    group by 1
)

select
    o.opportunity_id,
    o.account_id,
    o.stage,
    o.amount_cents,
    o.created_at,
    o.close_date,
    o.owner_name,
    o.acquisition_channel,
    b.first_stage_at,
    b.last_stage_at,
    b.stage_events,
    o.stage = 'closed_won' as is_won,
    o.stage in ('closed_won', 'closed_lost') as is_closed
from {{ ref('stg_opportunities') }} as o
left join bounds as b
    on o.opportunity_id = b.opportunity_id
