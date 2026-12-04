# Architecture

GTM Intelligence separates synthetic source data, the warehouse, a read-only API, and the dashboard.

```text
Python generator (seed 42)
  -> Parquet files + expected_revenue_monthly ledger
  -> DuckDB raw schema
  -> dbt staging / intermediate / marts
  -> FastAPI (API key, parameterized SQL, aggregate cache)
  -> React dashboard
```

The ground-truth ledger is produced by the generator from the same subscription-change rules the warehouse replays. dbt models do not read that ledger except in the reconciliation test.

## Trust boundaries

- The browser never receives warehouse credentials. It sends `X-API-Key` to FastAPI.
- Analytics queries open DuckDB read-only. Approval records go to a separate `ops.duckdb` file.
- BigQuery is a second dbt target in `warehouse/profiles.yml.example`. This repository runs and measures DuckDB. A BigQuery run is not claimed until a project and service account exist.
- Published numbers in `docs/evaluation_report.md` are measured results, not the acceptance targets in the product brief.

## Orchestration

GitHub Actions workflow `.github/workflows/warehouse.yml` generates data, loads DuckDB, and runs `dbt build`. Airflow is intentionally not used.

## Incremental processing

`int_deduped_events` and `fact_usage_daily` are incremental with a 7-day lookback so late-arriving events inside that window replace the affected keys instead of appending a second copy.
