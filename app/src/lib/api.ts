const KEY = import.meta.env.VITE_API_KEY || "demo-local-key";

export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`/api${path}`, {
    ...init,
    headers: {
      "X-API-Key": KEY,
      ...(init?.body ? { "Content-Type": "application/json" } : {}),
      ...(init?.headers || {}),
    },
  });
  if (!response.ok) {
    throw new Error(await response.text());
  }
  const type = response.headers.get("content-type") || "";
  if (type.includes("text/csv")) {
    return (await response.text()) as T;
  }
  return response.json() as Promise<T>;
}

export type Revenue = {
  data_as_of: string;
  segment: string;
  current: {
    month_start: string;
    mrr_cents: number;
    arr_cents: number;
    new_mrr_cents: number;
    expansion_mrr_cents: number;
    churn_mrr_cents: number;
    new_customers: number;
    nrr: number | null;
    activation_rate: number | null;
  };
  previous: { month_start: string; mrr_cents: number; nrr: number | null; activation_rate: number | null } | null;
  deltas: { mrr_pct: number | null; nrr_pp: number | null; activation_pp: number | null };
  at_risk_accounts: number;
  trend: { month_start: string; mrr_cents: number }[];
};

export type Movement = {
  account_id: string;
  account_name: string;
  segment: string;
  plan: string;
  ending_mrr_cents: number;
  expansion_mrr_cents: number;
  churn_mrr_cents: number;
};

export type Account = {
  account_id: string;
  account_name: string;
  segment: string;
  plan: string;
  owner_name: string;
  current_mrr_cents: number;
  renewal_date: string | null;
  last_activity_at: string | null;
  activated_at: string | null;
  industry: string;
  acquisition_channel: string;
  health_score?: number;
  suggested_action?: string;
  days_inactive?: number;
  events_last_30?: number;
  data_as_of?: string;
};

export type Funnel = {
  data_as_of: string;
  win_rate: number | null;
  stages: { name: string; count: number; note?: string }[];
};

export type Opportunity = {
  opportunity_id: string;
  account_id: string;
  account_name: string;
  stage: string;
  amount_cents: number;
  owner_name: string;
  acquisition_channel: string;
};

export type HealthRow = {
  account_id: string;
  account_name: string;
  owner_name: string;
  segment: string;
  plan: string;
  current_mrr_cents: number;
  renewal_date: string | null;
  health_score: number;
  days_inactive: number | null;
  usage_declining: boolean;
  renewal_soon: boolean;
  failed_payment: boolean;
  suggested_action: string;
};

export type Quality = {
  data_as_of: string;
  trustworthy: boolean;
  duplicate_event_rows: number;
  expected_duplicate_event_rows: number;
  duplicate_invoice_rows: number;
  expected_duplicate_invoice_rows: number;
  orphan_invoices: number;
  failing_tests: string[];
  reconciliation: { agreement: number; matched_rows: number; total_rows: number; target: number };
  run: { source_max_timestamp: string | null; loaded_at: string | null; dbt_finished_at: string | null; status: string } | null;
};
