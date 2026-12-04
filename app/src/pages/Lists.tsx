import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Freshness, Panel, State } from "../components/Shell";
import { api } from "../lib/api";

const NAMES = [
  ["newly_activated", "Newly activated"],
  ["expansion_potential", "Expansion potential"],
  ["at_risk_renewals", "At-risk renewals"],
] as const;

type Row = { account_id: string; account_name: string; owner_name?: string; [key: string]: string | number | null | undefined };

export default function Lists() {
  const [name, setName] = useState<(typeof NAMES)[number][0]>("at_risk_renewals");
  const [criteria, setCriteria] = useState("");
  const [rows, setRows] = useState<Row[]>([]);
  const [asOf, setAsOf] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [note, setNote] = useState("");

  useEffect(() => {
    setLoading(true);
    api<{ criteria: string; rows: Row[]; data_as_of: string }>(`/lists/${name}`)
      .then((page) => {
        setCriteria(page.criteria);
        setRows(page.rows);
        setAsOf(page.data_as_of);
        setError("");
      })
      .catch((err: Error) => setError(err.message))
      .finally(() => setLoading(false));
  }, [name]);

  async function exportCsv() {
    const csv = await api<string>(`/lists/${name}/export`, { method: "POST" });
    const blob = new Blob([csv], { type: "text/csv" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `${name}.csv`;
    link.click();
    URL.revokeObjectURL(url);
  }

  async function propose() {
    const accountIds = rows.slice(0, 5).map((row) => row.account_id);
    const created = await api<{ proposal_id: string; status: string }>("/automation/proposals", {
      method: "POST",
      body: JSON.stringify({ list_name: name, account_ids: accountIds }),
    });
    const approved = await api<{ status: string; crm_write: string }>(`/automation/${created.proposal_id}/approve`, {
      method: "POST",
    });
    setNote(`Proposal ${created.proposal_id} is ${approved.status}. CRM write ${approved.crm_write}.`);
  }

  return (
    <div>
      <div className="mb-4 flex flex-wrap gap-2">
        {NAMES.map(([id, label]) => (
          <button key={id} className={`rounded-md border border-line px-3 py-1.5 text-sm ${name === id ? "bg-card" : "text-muted"}`} onClick={() => setName(id)}>
            {label}
          </button>
        ))}
      </div>
      <Panel title="Selection criteria">
        <p className="text-sm">{criteria}</p>
        <div className="mt-3 flex gap-2">
          <button data-testid="export-csv" className="rounded-md bg-accent px-3 py-1.5 text-sm text-ink" onClick={() => exportCsv().catch((err: Error) => setError(err.message))}>
            Export CSV
          </button>
          <button className="rounded-md border border-line px-3 py-1.5 text-sm" onClick={() => propose().catch((err: Error) => setError(err.message))}>
            Propose and approve
          </button>
        </div>
        {note ? <p className="mt-2 text-sm text-good">{note}</p> : null}
      </Panel>
      <div className="mt-4">
        <State error={error} loading={loading} />
        <table className="w-full text-left text-sm">
          <thead className="text-muted"><tr><th>Account</th><th>Owner</th></tr></thead>
          <tbody>
            {rows.slice(0, 15).map((row) => (
              <tr key={row.account_id} className="border-t border-line">
                <td className="py-2"><Link className="text-accent" to={`/accounts/${row.account_id}`}>{row.account_name}</Link></td>
                <td>{row.owner_name || "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <Freshness value={asOf} />
    </div>
  );
}
