# Evaluation report

Measured on 2026-12-04 against the local DuckDB warehouse. These are results from this machine, not a BigQuery or production deployment. Targets that were not run stay open.

| Check | Result | Evidence |
| --- | --- | --- |
| 1,000,000+ product events | Met | Generator wrote 1,055,000 event rows (1,050,000 ids plus 5,000 duplicate deliveries). |
| 21 dbt models | Met | `dbt build` reported 24 models and 1 opportunity snapshot. |
| 40+ data tests | Met | `dbt test`: 87 passed, 0 failed, 0 warned. |
| Revenue reconciliation ≥ 99.9% | Met | 92,223 of 92,223 account-months matched the independent ledger exactly (agreement 1.0). Tolerance is 1 cent. |
| Idempotent replay | Met | Replaying the event file left `int_deduped_events` at 1,050,000 rows and `fact_usage_daily` at 883,627 rows. Extra fact rows: 0. Raw events were restored afterward. |
| Late-arriving events | Met | 2,000 events dated 2026-11-28 and ingested 2026-12-03 were all present after an incremental run. That day's event count moved from 3,954 to 5,954. |
| Duplicate invoice injection | Met | `assert_duplicate_invoices_match_manifest` passed, failed after one extra duplicate row, and passed again after that row was deleted. |
| Freshness timestamps | Recorded | `raw.pipeline_runs` stores source max timestamp, loaded_at, and dbt_finished_at. A ≤2 hour lag after a schedule was not observed across repeated scheduled runs. |
| API p95 < 2s | Met on this host | Locust 200 users, spawn rate 40, 20 seconds, against `127.0.0.1:8000`. 13,571 requests, 0 failures. Aggregated p95 was 3 ms and p99 was 28 ms. The run includes authentication, DuckDB reads, and the 60 second aggregate cache. It is not a BigQuery or multi-region measurement. |
| 100 consecutive scheduled runs | Not run | `.github/workflows/warehouse.yml` is the scheduled job. No history of 100 runs exists yet. |
| Unauthorized access tests | Met | pytest: missing API key returns 401, a SQL-injection segment is rejected with 422, and invoice rows for an account cannot be steered to another account. |
| Playwright journeys | Met | 4 passed: overview freshness, enterprise funnel plus lists, health owner drilldown, reconciliation page. |
| BigQuery execution | Not run | No GCP project or service account was configured. `warehouse/profiles.yml.example` has the target. |

## Counts from the seed-42 manifest

Accounts 10,000. Users 50,000. Subscriptions 15,000. Subscription changes 30,000. Opportunities 25,000. Invoices 100,000, including 500 duplicate extra rows and 500 orphan subscription ids.

## Not claimed

Resume bullets that require a hosted API, a BigQuery run, or 100 successful scheduled runs are not completed claims. The local measurements above are the ones this repository has evidence for.
