select *
from {{ ref('fact_revenue_monthly') }}
where ending_mrr_cents
    != starting_mrr_cents
    + new_mrr_cents
    + reactivation_mrr_cents
    + expansion_mrr_cents
    - contraction_mrr_cents
    - churn_mrr_cents
