import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Freshness, Panel, State } from "../components/Shell";
import { api, type Funnel, type Opportunity } from "../lib/api";
import { money, pct } from "../lib/format";

export default function Funnel() {
  const [segment, setSegment] = useState("");
  const [channel, setChannel] = useState("");
  const [data, setData] = useState<Funnel | null>(null);
  const [rows, setRows] = useState<Opportunity[]>([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const query = new URLSearchParams({ start: "2026-07-01", end: "2026-12-01" });
    if (segment) query.set("segment", segment);
    if (channel) query.set("channel", channel);
    setLoading(true);
    Promise.all([
      api<Funnel>(`/funnel?${query}`),
      api<{ rows: Opportunity[] }>(`/funnel/opportunities?${query}&limit=8`),
    ])
      .then(([funnel, opps]) => {
        setData(funnel);
        setRows(opps.rows);
        setError("");
      })
      .catch((err: Error) => setError(err.message))
      .finally(() => setLoading(false));
  }, [segment, channel]);

  const max = Math.max(...(data?.stages.map((stage) => stage.count) || [1]), 1);

  return (
    <div>
      <div className="mb-4 flex flex-wrap gap-3">
        <select data-testid="funnel-segment" aria-label="Segment" className="rounded-md border border-line bg-ink px-3 py-2" value={segment} onChange={(event) => setSegment(event.target.value)}>
          <option value="">All segments</option>
          <option value="smb">SMB</option>
          <option value="mid_market">Mid-market</option>
          <option value="enterprise">Enterprise</option>
        </select>
        <select aria-label="Channel" className="rounded-md border border-line bg-ink px-3 py-2" value={channel} onChange={(event) => setChannel(event.target.value)}>
          <option value="">All channels</option>
          <option value="organic">Organic</option>
          <option value="paid_search">Paid search</option>
          <option value="partner">Partner</option>
          <option value="outbound">Outbound</option>
        </select>
      </div>
      <State error={error} loading={loading} />
      {data ? (
        <>
          <Panel title="Visitor to closed-won">
            <div className="space-y-3">
              {data.stages.map((stage) => (
                <div key={stage.name}>
                  <div className="mb-1 flex justify-between text-sm">
                    <span className="capitalize">{stage.name.replace("_", " ")}</span>
                    <span>{stage.count.toLocaleString()}</span>
                  </div>
                  <div className="h-2 rounded bg-ink">
                    <div className="h-2 rounded bg-accent" style={{ width: `${Math.max(4, (stage.count / max) * 100)}%` }} />
                  </div>
                  {stage.note ? <p className="mt-1 text-xs text-muted">{stage.note}</p> : null}
                </div>
              ))}
            </div>
            <p className="mt-4 text-sm text-muted">Win rate {pct(data.win_rate)} of closed opportunities. Unweighted pipeline is on the opportunity rows.</p>
          </Panel>
          <div className="mt-4">
            <Panel title="Opportunity drilldown">
              <table className="w-full text-left text-sm">
                <thead className="text-muted">
                  <tr><th>Account</th><th>Stage</th><th>Amount</th><th>Owner</th></tr>
                </thead>
                <tbody>
                  {rows.map((row) => (
                    <tr key={row.opportunity_id} className="border-t border-line">
                      <td className="py-2"><Link className="text-accent" to={`/accounts/${row.account_id}`}>{row.account_name}</Link></td>
                      <td>{row.stage}</td>
                      <td>{money(row.amount_cents)}</td>
                      <td>{row.owner_name}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </Panel>
          </div>
          <Freshness value={data.data_as_of} />
        </>
      ) : null}
    </div>
  );
}
