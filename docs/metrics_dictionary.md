# Metrics dictionary

Reporting timezone is UTC. Amounts are integer cents. Comparison tolerance is 1 cent. The reporting clock is pinned at 2026-12-01.

| KPI | Definition |
| --- | --- |
| Activation rate | Accounts whose first `activation_completed` is within 14 days of signup, divided by accounts that signed up in the cohort. |
| MRR | Normalized recurring revenue active at month-end. Ending = starting + new + reactivation + expansion − contraction − churn. |
| ARR | MRR × 12. |
| Logo churn | Customers with starting MRR > 0 who end the month at 0, divided by customers with starting MRR > 0. |
| NRR | (Starting MRR − churn − contraction + expansion) / starting MRR. Reactivation is excluded from this ratio. |
| Expansion MRR | Positive recurring change from customers already in the starting base. |
| New MRR | First paid subscription on an account. |
| Reactivation MRR | A new subscription after a prior churn. It is not expansion and is not in that month's starting base. |
| Win rate | Closed-won opportunities divided by all closed opportunities in the period. |
| Pipeline coverage | Unweighted open pipeline amount divided by the monthly bookings target of 5,000,000 cents. The UI labels this "unweighted". |

## Treatments

- **Refunds.** Negative invoice lines. They do not alter subscription MRR.
- **Annual prepay.** The invoice is the annual amount. MRR is that amount / 12, stored directly as the subscription's monthly cents (the price list is already monthly).
- **Reactivations.** Count as reactivation MRR, not new and not expansion, when the account already had a churned subscription.
- **Trials.** Signup through the first `new` change. Unconverted accounts have users and events but no subscription changes and no ledger rows.
- **Failed payments.** Invoice status `failed` is a health signal, not an MRR reversal.
- **Duplicate billing deliveries.** Same `invoice_id` more than once. Dedup keeps one row. Counts are checked against the manifest.
- **Health score.** Rule-based, not a model. Start at 100. Subtract 30 if inactive more than 21 days, 10 more if inactive more than 45, 25 if the last 30 days of events are under 70% of the prior 30, 15 if renewal is within 30 days, 20 if a failed invoice exists in the last 60 days. Floor at 0.

Suggested actions come from those same flags, in the order: failed payment, declining usage near renewal, inactivity, otherwise no immediate action.
