import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { Area, AreaChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Freshness, Panel, State } from "../components/Shell";
import { api, type Movement, type Revenue } from "../lib/api";
import { money, monthLabel, pct, signedPct, signedPp } from "../lib/format";

export default function Overview() {
  const [params, setParams] = useSearchParams();
  const segment = params.get("segment") || "";
  const [data, setData] = useState<Revenue | null>(null);
  const [rows, setRows] = useState<Movement[]>([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const query = new URLSearchParams({ start: "2026-07-01", end: "2026-12-01" });
    if (segment) query.set("segment", segment);
    setLoading(true);
    Promise.all([
      api<Revenue>(`/revenue?${query}`),
      api<{ rows: Movement[] }>(`/revenue/movements?month=2026-11-01&limit=8${segment ? `&segment=${segment}` : ""}`),
    ])
      .then(([revenue, movements]) => {
        setData(revenue);
        setRows(movements.rows);
        setError("");
      })
      .catch((err: Error) => setError(err.message))
      .finally(() => setLoading(false));
  }, [segment]);

  const chart = (data?.trend || []).map((point) => ({
    month: monthLabel(point.month_start),
    mrr: Math.round(point.mrr_cents / 100),
  }));

  return (
    <div>
      <div className="mb-4 flex items-center justify-between">
        <p className="text-sm text-muted">6-month view · Jul to Dec</p>
        <select
          aria-label="Segment"
          className="rounded-md border border-line bg-ink px-3 py-2"
          value={segment}
          onChange={(event) => {
            const next = new URLSearchParams(params);
            if (event.target.value) next.set("segment", event.target.value);
            else next.delete("segment");
            setParams(next);
          }}
        >
          <option value="">All segments</option>
          <option value="smb">SMB</option>
          <option value="mid_market">Mid-market</option>
          <option value="enterprise">Enterprise</option>
        </select>
      </div>
      <State error={error} loading={loading} />
      {data ? (
        <>
          <div className="grid gap-4 md:grid-cols-4">
            <Panel title="Monthly recurring revenue">
              <p className="text-3xl font-semibold">{money(data.current.mrr_cents)}</p>
              <p className="text-sm text-good">{signedPct(data.deltas.mrr_pct)}</p>
              <p className="mt-2 text-xs text-muted">ARR {money(data.current.arr_cents)}</p>
            </Panel>
            <Panel title="Activation rate">
              <p className="text-3xl font-semibold">{pct(data.current.activation_rate)}</p>
              <p className="text-sm text-good">{signedPp(data.deltas.activation_pp)}</p>
            </Panel>
            <Panel title="Net revenue retention">
              <p className="text-3xl font-semibold">{pct(data.current.nrr, 0)}</p>
              <p className="text-sm text-muted">{signedPp(data.deltas.nrr_pp)} vs prior month</p>
            </Panel>
            <Panel title="At-risk accounts">
              <p className="text-3xl font-semibold">{data.at_risk_accounts}</p>
              <Link className="text-sm text-accent" to="/health">Review</Link>
            </Panel>
          </div>
          <div className="mt-4 grid gap-4 lg:grid-cols-5">
            <Panel title="Revenue trends">
              <div className="h-56 lg:col-span-3">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={chart}>
                    <XAxis dataKey="month" stroke="#93a4c3" fontSize={12} />
                    <YAxis stroke="#93a4c3" fontSize={12} />
                    <Tooltip />
                    <Area dataKey="mrr" stroke="#8eb6ff" fill="#1d3f73" />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </Panel>
            <div className="lg:col-span-2">
              <Panel title="November movements">
                <ul className="space-y-2 text-sm">
                  {rows.map((row) => (
                    <li key={row.account_id} className="flex justify-between gap-3">
                      <Link className="text-accent" to={`/accounts/${row.account_id}`}>{row.account_name}</Link>
                      <span>{money(row.ending_mrr_cents)}</span>
                    </li>
                  ))}
                </ul>
              </Panel>
            </div>
          </div>
          <p className="mt-4 text-sm text-muted">
            New MRR {money(data.current.new_mrr_cents)} · Expansion {money(data.current.expansion_mrr_cents)} · Churn {money(data.current.churn_mrr_cents)} · New customers {data.current.new_customers}
          </p>
          <Freshness value={data.data_as_of} />
        </>
      ) : null}
    </div>
  );
}
