import { useEffect, useState } from "react";
import { Freshness, Panel, State } from "../components/Shell";
import { api, type Quality } from "../lib/api";
import { pct } from "../lib/format";

export default function Quality() {
  const [data, setData] = useState<Quality | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api<Quality>("/pipeline/health")
      .then(setData)
      .catch((err: Error) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div>
      <State error={error} loading={loading} />
      {data ? (
        <>
          <div className="grid gap-4 md:grid-cols-3">
            <Panel title="Reconciliation agreement">
              <p className="text-3xl font-semibold" data-testid="reconciliation">{pct(data.reconciliation.agreement, 2)}</p>
              <p className="text-xs text-muted">{data.reconciliation.matched_rows.toLocaleString()} of {data.reconciliation.total_rows.toLocaleString()} account-months. Target {pct(data.reconciliation.target, 1)}.</p>
            </Panel>
            <Panel title="Duplicate events">
              <p className="text-3xl font-semibold">{data.duplicate_event_rows}</p>
              <p className="text-xs text-muted">Manifest expects {data.expected_duplicate_event_rows}</p>
            </Panel>
            <Panel title="Billing defects">
              <p className="text-sm">Duplicate invoice rows {data.duplicate_invoice_rows} / expected {data.expected_duplicate_invoice_rows}</p>
              <p className="text-sm">Orphan invoices {data.orphan_invoices}</p>
            </Panel>
          </div>
          <div className="mt-4">
            <Panel title="Pipeline run">
              <p className="text-sm">Status {data.run?.status || "unknown"} · trustworthy {data.trustworthy ? "yes" : "no"}</p>
              <p className="text-sm text-muted">Source max {data.run?.source_max_timestamp || "—"}</p>
              <p className="text-sm text-muted">Loaded {data.run?.loaded_at || "—"}</p>
              <p className="text-sm text-muted">dbt finished {data.run?.dbt_finished_at || "—"}</p>
              <p className="mt-2 text-sm">Failing tests: {data.failing_tests.length ? data.failing_tests.join(", ") : "none in the latest run_results.json"}</p>
            </Panel>
          </div>
          <Freshness value={data.data_as_of} />
        </>
      ) : null}
    </div>
  );
}
