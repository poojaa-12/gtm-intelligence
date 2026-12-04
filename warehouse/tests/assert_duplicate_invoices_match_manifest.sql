with actual as (
    select count(*) - count(distinct invoice_id) as extra_rows
    from {{ source('gtm_raw', 'invoices') }}
),
expected as (
    select cast(value as bigint) as extra_rows
    from {{ source('gtm_raw', 'manifest_metrics') }}
    where key = 'invoice_duplicate_extra_rows'
)
select actual.extra_rows, expected.extra_rows
from actual
cross join expected
where actual.extra_rows != expected.extra_rows
