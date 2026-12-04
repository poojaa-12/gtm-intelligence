select
    month_start,
    sum(starting_mrr_cents)::bigint as starting_mrr_cents,
    sum(new_mrr_cents)::bigint as new_mrr_cents,
    sum(expansion_mrr_cents)::bigint as expansion_mrr_cents,
    sum(contraction_mrr_cents)::bigint as contraction_mrr_cents,
    sum(churn_mrr_cents)::bigint as churn_mrr_cents,
    sum(reactivation_mrr_cents)::bigint as reactivation_mrr_cents,
    sum(ending_mrr_cents)::bigint as ending_mrr_cents,
    count(*) filter (where starting_mrr_cents > 0)::bigint as starting_customers,
    count(*) filter (where starting_mrr_cents > 0 and ending_mrr_cents = 0)::bigint as churned_customers,
    count(*) filter (where new_mrr_cents > 0)::bigint as new_customers,
    case
        when sum(starting_mrr_cents) = 0 then null
        else (
            sum(starting_mrr_cents) - sum(churn_mrr_cents) - sum(contraction_mrr_cents) + sum(expansion_mrr_cents)
        ) * 1.0 / sum(starting_mrr_cents)
    end as nrr,
    case
        when count(*) filter (where starting_mrr_cents > 0) = 0 then null
        else count(*) filter (where starting_mrr_cents > 0 and ending_mrr_cents = 0) * 1.0
            / count(*) filter (where starting_mrr_cents > 0)
    end as logo_churn_rate
from {{ ref('fact_revenue_monthly') }}
group by 1
