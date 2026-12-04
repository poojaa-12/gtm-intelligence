with ranked as (
    select
        invoice_id,
        subscription_id,
        account_id,
        amount_cents,
        billing_period_start,
        billing_period_end,
        status,
        is_refund,
        is_orphan,
        row_number() over (
            partition by invoice_id
            order by billing_period_start, amount_cents
        ) as rn
    from {{ ref('stg_invoices') }}
)

select
    invoice_id,
    subscription_id,
    account_id,
    amount_cents,
    billing_period_start,
    billing_period_end,
    status,
    is_refund,
    is_orphan
from ranked
where rn = 1
