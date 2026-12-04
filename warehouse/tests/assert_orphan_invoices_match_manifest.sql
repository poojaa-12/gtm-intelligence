with actual as (
    select count(*) as orphan_rows
    from {{ ref('stg_invoices') }} as i
    where not exists (
        select 1
        from {{ ref('stg_subscriptions') }} as s
        where s.subscription_id = i.subscription_id
    )
),
expected as (
    select cast(value as bigint) as orphan_rows
    from {{ source('gtm_raw', 'manifest_metrics') }}
    where key = 'invoice_orphan_rows'
)
select actual.orphan_rows, expected.orphan_rows
from actual
cross join expected
where actual.orphan_rows != expected.orphan_rows
