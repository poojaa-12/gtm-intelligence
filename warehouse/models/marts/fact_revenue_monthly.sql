{{ warehouse_partition('month_start') }}

select
    account_id,
    month_start,
    starting_mrr_cents,
    new_mrr_cents,
    expansion_mrr_cents,
    contraction_mrr_cents,
    churn_mrr_cents,
    reactivation_mrr_cents,
    ending_mrr_cents
from {{ ref('int_revenue_movements') }}
