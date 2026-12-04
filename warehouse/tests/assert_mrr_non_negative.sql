select *
from {{ ref('fact_revenue_monthly') }}
where ending_mrr_cents < 0
    or starting_mrr_cents < 0
    or expansion_mrr_cents < 0
    or churn_mrr_cents < 0
