# GTM Intelligence

Revenue analytics for a synthetic B2B SaaS company. A seeded Python generator builds CRM, product, and billing data plus an independent MRR ledger. dbt on DuckDB transforms it. FastAPI serves the marts. The React app is the revenue command center.

Acceptance targets from the product brief (99.9% reconciliation, API p95 under 2 seconds, 99% scheduled-run reliability) are targets. [docs/evaluation_report.md](docs/evaluation_report.md) records only what was measured.

## Layout

```text
ingestion/     generator, loader, manifests
warehouse/     dbt project
api/           FastAPI
app/           React dashboard
benchmarks/    replay, late events, duplicate injection, locust
e2e/           Playwright journeys
docs/          contracts, metrics, architecture, evaluation
```

## Run

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env

python -m ingestion.generate_data
python -m ingestion.load_duckdb
cd warehouse && dbt build --profiles-dir .
cd ..
python -m ingestion.mark_build_finished

uvicorn api.main:app --reload --port 8000
```

In another shell:

```bash
cd app
npm install
npm run dev
```

The dashboard uses `X-API-Key: demo-local-key` (see `.env.example`). Open http://127.0.0.1:5173.

DuckDB is the default warehouse. `warehouse/profiles.yml.example` shows the BigQuery target. No cloud benchmark is claimed from a local run.

## Tests

```bash
cd warehouse && dbt test --profiles-dir .
cd ..
pytest api/tests ingestion/tests
python benchmarks/reconciliation/replay.py
python benchmarks/reconciliation/late_events.py
python benchmarks/reconciliation/inject_duplicate.py
```
