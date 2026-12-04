{{ config(
    materialized='incremental',
    unique_key=['account_id', 'activity_date'],
    incremental_strategy='delete+insert'
) }}
{{ warehouse_partition('activity_date') }}

select
    account_id,
    cast(occurred_at as date) as activity_date,
    count(*)::bigint as event_count,
    count(distinct user_id)::bigint as active_users,
    sum(case when event_type = 'activation_completed' then 1 else 0 end)::bigint as activation_events,
    max(ingested_at) as max_ingested_at
from {{ ref('int_deduped_events') }}
{% if is_incremental() %}
where cast(occurred_at as date) >= (
    select coalesce(max(activity_date), date '1970-01-01') - interval '7 days'
    from {{ this }}
)
{% endif %}
group by 1, 2
