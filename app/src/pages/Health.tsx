import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Freshness, Panel, State } from "../components/Shell";
import { api, type HealthRow } from "../lib/api";
import { money } from "../lib/format";

export default function Health() {
  const [rows, setRows] = useState<HealthRow[]>([]);
  const [asOf, setAsOf] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api<{ rows: HealthRow[]; data_as_of: string }>("/health/accounts?max_score=70&limit=20")
      .then((page) => {
        setRows(page.rows);
        setAsOf(page.data_as_of);
      })
      .catch((err: Error) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div>
      <Panel title="Rule-based health, lowest scores first">
        <State error={error} loading={loading} />
        <table className="w-full text-left text-sm">
          <thead className="text-muted">
            <tr><th>Account</th><th>Owner</th><th>Score</th><th>MRR</th><th>Renewal</th><th>Action</th></tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.account_id} className="border-t border-line">
                <td className="py-2"><Link className="text-accent" to={`/accounts/${row.account_id}`}>{row.account_name}</Link></td>
                <td data-testid="health-owner">{row.owner_name}</td>
                <td>{row.health_score}</td>
                <td>{money(row.current_mrr_cents)}</td>
                <td>{row.renewal_date || "—"}</td>
                <td className="max-w-xs text-muted">{row.suggested_action}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="mt-3 text-xs text-muted">Score starts at 100 and subtracts points for inactivity, a 30-day usage drop, a renewal inside 30 days, and a failed invoice. It is not a predictive model.</p>
      </Panel>
      <Freshness value={asOf} />
    </div>
  );
}
