# Data contracts

Seed `42`. Business clock pinned at `AS_OF_DATE = 2026-12-01` (UTC). Money is integer US cents. Dates are UTC.

## Sources

| Table | Key | Notes |
| --- | --- | --- |
| accounts | account_id | 10,000 SaaS accounts |
| users | user_id | 50,000 users, many per account |
| events | event_id | 1,000,000+ rows; duplicate `event_id` deliveries are intentional |
| opportunities | opportunity_id | Current CRM state |
| opportunity_stage_events | stage_event_id | Append-only stage history |
| subscriptions | subscription_id | Non-overlapping per account |
| subscription_changes | change_id | MRR source of truth: new, expansion, contraction, churn, reactivation |
| invoices | invoice_id | Billing artifacts. Duplicate ids and orphan subscription ids are intentional |
| expected_revenue_monthly | account_id + month_start | Independent ledger. Warehouse models must not use it except reconciliation |
| web_visits | visit_id | Pre-signup traffic by month and channel |
| manifest_metrics | key | Counts the generator promises |

## Event taxonomy

`page_view`, `session_start`, `feature_used`, `invite_sent`, `activation_completed`, `billing_viewed`.

Activation is the first `activation_completed` for an account. It counts toward activation rate only when it occurs within 14 days of `signup_at`.

## Subscription rules

- Plans: `starter` 4900, `growth` 14900, `scale` 49900 cents per month.
- Annual subscriptions bill `mrr * 12` on the anniversary and still carry the monthly MRR.
- A later subscription on the same account starts only after the previous one churns. Its first change type is `reactivation`.
- `prior_mrr_cents` of each change equals the previous `new_mrr_cents` for that account (or 0).
- Refunds are negative invoice rows and do not change subscription MRR.
- Duplicate event rows share `event_id` and keep the earliest `ingested_at` after deduplication.
- Late events are delivered in `events_late.parquet` and are not part of the initial load.

## Defect manifest

The generator writes `ingestion/manifests/generation_manifest.json` and `raw.manifest_metrics`. Tests compare duplicate events, duplicate invoices, and orphan invoices to those keys.
