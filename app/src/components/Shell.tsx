import { NavLink, Outlet } from "react-router-dom";

const links = [
  ["/", "Overview"],
  ["/funnel", "Funnel"],
  ["/health", "Health"],
  ["/quality", "Data quality"],
  ["/lists", "Lists"],
];

export function Shell() {
  return (
    <div className="min-h-screen">
      <header className="border-b border-line">
        <div className="mx-auto flex max-w-6xl flex-wrap items-end justify-between gap-4 px-6 py-5">
          <div>
            <p className="text-xs uppercase tracking-[0.18em] text-accent">GTM Intelligence</p>
            <h1 className="text-2xl font-semibold">Revenue command center</h1>
          </div>
          <span className="rounded-full border border-line px-3 py-1 text-xs text-muted">Demo data</span>
        </div>
        <nav className="mx-auto flex max-w-6xl gap-2 px-6 pb-4">
          {links.map(([to, label]) => (
            <NavLink
              key={to}
              to={to}
              end={to === "/"}
              className={({ isActive }) =>
                `rounded-md px-3 py-1.5 text-sm ${isActive ? "bg-card text-white" : "text-muted"}`
              }
            >
              {label}
            </NavLink>
          ))}
        </nav>
      </header>
      <main className="mx-auto max-w-6xl px-6 py-6">
        <Outlet />
      </main>
    </div>
  );
}

export function Panel({ title, children }: { title?: string; children: React.ReactNode }) {
  return (
    <section className="rounded-xl border border-line bg-card p-5">
      {title ? <h2 className="mb-3 text-sm font-medium text-muted">{title}</h2> : null}
      {children}
    </section>
  );
}

export function Freshness({ value }: { value?: string }) {
  return (
    <p className="mt-6 text-xs text-muted" data-testid="data-as-of">
      Metrics validated against warehouse models
      {value ? ` · data as of ${value}` : ""}
    </p>
  );
}

export function State({ error, loading }: { error: string; loading: boolean }) {
  if (loading) return <p className="text-muted">Loading warehouse metrics…</p>;
  if (error) return <p className="text-bad">{error}</p>;
  return null;
}
