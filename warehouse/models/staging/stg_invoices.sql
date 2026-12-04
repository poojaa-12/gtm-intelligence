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
from {{ source('gtm_raw', 'invoices') }}
