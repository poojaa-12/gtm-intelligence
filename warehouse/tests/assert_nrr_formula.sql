select *
from {{ ref('mart_revenue_retention') }}
where starting_mrr_cents > 0
    and abs(
        nrr - (
            (starting_mrr_cents - churn_mrr_cents - contraction_mrr_cents + expansion_mrr_cents) * 1.0
            / starting_mrr_cents
        )
    ) > 0.0000001
