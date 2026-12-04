import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { Freshness, Panel, State } from "../components/Shell";
import { api, type Account } from "../lib/api";
import { money } from "../lib/format";

type EventRow = { event_id: string; event_type: string; occurred_at: string; user_id: string };
type InvoiceRow = { invoice_id: string; amount_cents: number; status: string; billing_period_start: string; account_id: string };

export default function AccountPage() {
  const { accountId = "" } = useParams();
  const [account, setAccount] = useState<Account | null>(null);
  const [events, setEvents] = useState<EventRow[]>([]);
  const [invoices, setInvoices] = useState<InvoiceRow[]>([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    Promise.all([
      api<Account>(`/accounts/${accountId}`),
      api<{ rows: EventRow[] }>(`/accounts/${accountId}/events?limit=12`),
      api<{ rows: InvoiceRow[] }>(`/accounts/${accountId}/invoices?limit=12`),
    ])
      .then(([profile, eventPage, invoicePage]) => {
        setAccount(profile);
        setEvents(eventPage.rows);
        setInvoices(invoicePage.rows);
        setError("");
      })
      .catch((err: Error) => setError(err.message))
      .finally(() => setLoading(false));
  }, [accountId]);

  return (
    <div>
      <Link className="text-sm text-accent" to="/">Back to overview</Link>
      <State error={error} loading={loading} />
      {account ? (
        <>
          <h2 className="mt-3 text-2xl font-semibold">{account.account_name}</h2>
          <p className="text-sm text-muted" data-testid="account-owner">Owner {account.owner_name}</p>
          <div className="mt-4 grid gap-4 md:grid-cols-4">
            <Panel title="Plan">{account.plan}</Panel>
            <Panel title="Current MRR">{money(account.current_mrr_cents)}</Panel>
            <Panel title="Renewal">{account.renewal_date || "—"}</Panel>
            <Panel title="Activation">{account.activated_at ? account.activated_at.slice(0, 10) : "Not activated"}</Panel>
          </div>
          <div className="mt-4 grid gap-4 md:grid-cols-2">
            <Panel title="Recent product events">
              <ul className="space-y-2 text-sm">
                {events.map((event) => (
                  <li key={event.event_id} className="flex justify-between gap-3">
                    <span>{event.event_type}</span>
                    <span className="text-muted">{event.occurred_at.slice(0, 10)}</span>
                  </li>
                ))}
              </ul>
            </Panel>
            <Panel title="Invoices">
              <ul className="space-y-2 text-sm">
                {invoices.map((invoice) => (
                  <li key={invoice.invoice_id} className="flex justify-between gap-3">
                    <span>{invoice.status}</span>
                    <span>{money(invoice.amount_cents)}</span>
                  </li>
                ))}
              </ul>
            </Panel>
          </div>
          <p className="mt-4 text-sm text-muted">
            {account.segment} · {account.industry} · {account.acquisition_channel} · last activity {account.last_activity_at?.slice(0, 10) || "—"} · health {account.health_score ?? "—"} · {account.suggested_action}
          </p>
          <Freshness value={account.data_as_of} />
        </>
      ) : null}
    </div>
  );
}
