{{ config(
    materialized='incremental',
    unique_key='event_id',
    incremental_strategy='delete+insert'
) }}

with ranked as (
    select
        event_id,
        user_id,
        account_id,
        event_type,
        occurred_at,
        ingested_at,
        row_number() over (
            partition by event_id
            order by ingested_at, occurred_at
        ) as rn
    from {{ ref('stg_events') }}
    {% if is_incremental() %}
    where ingested_at >= (
        select coalesce(max(ingested_at), timestamp '1970-01-01') - interval '7 days'
        from {{ this }}
    )
    {% endif %}
)

select
    event_id,
    user_id,
    account_id,
    event_type,
    occurred_at,
    ingested_at
from ranked
where rn = 1
