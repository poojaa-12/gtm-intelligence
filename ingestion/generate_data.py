"""Seeded synthetic CRM, product, and billing data plus an independent MRR ledger.

The ledger is built from subscription changes with the same rules the dbt
models replay. Run: python -m ingestion.generate_data
"""

from __future__ import annotations

import json
from calendar import monthrange
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
from faker import Faker

SEED = 42
AS_OF = date(2026, 12, 1)
N_ACCOUNTS = 10_000
N_USERS = 50_000
N_EVENTS = 1_050_000
N_DUP_EVENTS = 5_000
N_LATE_EVENTS = 2_000
N_OPPS = 25_000
N_ORPHAN_INVOICES = 500
N_DUP_INVOICES = 500
N_INVOICE_ROWS = 100_000

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "ingestion" / "data"
MANIFEST_PATH = ROOT / "ingestion" / "manifests" / "generation_manifest.json"

SEGMENTS = ("smb", "mid_market", "enterprise")
CHANNELS = ("organic", "paid_search", "partner", "outbound")
PLANS = ("starter", "growth", "scale")
PRICES = {"starter": 4900, "growth": 14900, "scale": 49900}
EVENT_TYPES = (
    "page_view",
    "session_start",
    "feature_used",
    "invite_sent",
    "billing_viewed",
)
OWNERS = tuple(f"Owner {i:02d}" for i in range(1, 25))
INDUSTRIES = (
    "Software",
    "Healthcare",
    "Finance",
    "Retail",
    "Education",
    "Manufacturing",
    "Media",
    "Logistics",
)
COUNTRIES = ("US", "CA", "GB", "DE", "AU", "FR", "NL", "SE")
VISIT_RATES = {"organic": 0.08, "paid_search": 0.05, "partner": 0.12, "outbound": 0.18}


def add_months(d: date, n: int) -> date:
    month_index = d.month - 1 + n
    year = d.year + month_index // 12
    month = month_index % 12 + 1
    day = min(d.day, monthrange(year, month)[1])
    return date(year, month, day)


def month_start(d: date) -> date:
    return date(d.year, d.month, 1)


def random_date(rng: np.random.Generator, start: date, end: date) -> date:
    span = (end - start).days
    return start + timedelta(days=int(rng.integers(0, span + 1)))


def next_renewal(start: date, interval: str, as_of: date) -> date:
    step = 12 if interval == "year" else 1
    current = start
    for _ in range(48):
        current = add_months(current, step)
        if current > as_of:
            return current
    return current


def initial_plan(segment: str, rng: np.random.Generator) -> tuple[str, int]:
    if segment == "smb":
        plan = "starter" if rng.random() < 0.7 else "growth"
    elif segment == "mid_market":
        plan = "growth" if rng.random() < 0.6 else "scale"
    else:
        plan = "scale"
    return plan, PRICES[plan]


def shift_plan(plan: str, direction: str) -> tuple[str, int]:
    index = PLANS.index(plan)
    if direction == "up":
        if index < 2:
            plan = PLANS[index + 1]
            return plan, PRICES[plan]
        return plan, int(PRICES[plan] * 1.2)
    if index > 0:
        plan = PLANS[index - 1]
        return plan, PRICES[plan]
    return plan, max(1000, int(PRICES[plan] * 0.8))


def schedule_subscriptions(
    n_subs: int, signup: date, as_of: date, rng: np.random.Generator
) -> list[dict]:
    cursor = signup + timedelta(days=int(rng.integers(1, 15)))
    spans = []
    for index in range(n_subs):
        is_last = index == n_subs - 1
        remaining = n_subs - index - 1
        latest_start = as_of - timedelta(days=remaining * 70 + 2)
        if cursor > latest_start:
            cursor = latest_start
        if cursor <= signup:
            cursor = signup + timedelta(days=1)
        start = cursor
        if not is_last:
            churn_on = start + timedelta(days=int(rng.integers(45, 100)))
            max_churn = as_of - timedelta(days=remaining * 70)
            if churn_on > max_churn:
                churn_on = max_churn
            if churn_on <= start:
                churn_on = start + timedelta(days=1)
            gap = int(rng.integers(15, 35))
            spans.append({"start": start, "second": churn_on, "kind": "churn"})
            cursor = churn_on + timedelta(days=gap)
        else:
            second = start + timedelta(days=int(rng.integers(30, 90)))
            if second > as_of:
                second = as_of
            if second <= start:
                second = min(as_of, start + timedelta(days=1))
            roll = float(rng.random())
            if second >= as_of:
                kind = "expansion" if roll < 0.5 else "contraction"
            elif roll < 0.34:
                kind = "expansion"
            elif roll < 0.67:
                kind = "contraction"
            else:
                kind = "churn"
            spans.append({"start": start, "second": second, "kind": kind})
    return spans


def build_ledger_rows(account_id: str, changes: list[dict], as_of: date) -> list[dict]:
    ordered = sorted(changes, key=lambda c: (c["effective_date"], c["change_id"]))
    running = 0
    for change in ordered:
        if change["prior_mrr_cents"] != running:
            raise AssertionError(
                f"{account_id} change {change['change_id']} prior {change['prior_mrr_cents']} != {running}"
            )
        running = change["new_mrr_cents"]

    rows = []
    index = 0
    mrr = 0
    month = month_start(ordered[0]["effective_date"])
    last = month_start(as_of)
    while month <= last:
        nxt = add_months(month, 1)
        starting = mrr
        new = expansion = contraction = churn = reactivation = 0
        while index < len(ordered) and ordered[index]["effective_date"] < nxt:
            change = ordered[index]
            kind = change["change_type"]
            if kind == "new":
                new += change["new_mrr_cents"]
            elif kind == "reactivation":
                reactivation += change["new_mrr_cents"]
            elif kind == "expansion":
                expansion += change["new_mrr_cents"] - change["prior_mrr_cents"]
            elif kind == "contraction":
                contraction += change["prior_mrr_cents"] - change["new_mrr_cents"]
            elif kind == "churn":
                churn += change["prior_mrr_cents"]
            else:
                raise AssertionError(kind)
            mrr = change["new_mrr_cents"]
            index += 1
        ending = starting + new + reactivation + expansion - contraction - churn
        if ending != mrr:
            raise AssertionError(
                f"{account_id} {month} identity {ending} != running {mrr}"
            )
        rows.append(
            {
                "account_id": account_id,
                "month_start": month,
                "starting_mrr_cents": starting,
                "new_mrr_cents": new,
                "expansion_mrr_cents": expansion,
                "contraction_mrr_cents": contraction,
                "churn_mrr_cents": churn,
                "reactivation_mrr_cents": reactivation,
                "ending_mrr_cents": ending,
            }
        )
        month = nxt
    if index != len(ordered):
        raise AssertionError(f"{account_id} left changes unapplied")
    return rows


def _dt(d: date) -> datetime:
    return datetime(d.year, d.month, d.day, tzinfo=timezone.utc)


def generate() -> dict:
    rng = np.random.default_rng(SEED)
    fake = Faker()
    Faker.seed(SEED)
    DATA.mkdir(parents=True, exist_ok=True)
    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)

    structure = np.array([0] * 3500 + [2] * 4500 + [3] * 2000)
    rng.shuffle(structure)
    segment_idx = rng.choice(3, size=N_ACCOUNTS, p=[0.55, 0.30, 0.15])
    segments = [SEGMENTS[i] for i in segment_idx]
    channels = [CHANNELS[i] for i in rng.integers(0, len(CHANNELS), size=N_ACCOUNTS)]
    industries = [INDUSTRIES[i] for i in rng.integers(0, len(INDUSTRIES), size=N_ACCOUNTS)]
    countries = [COUNTRIES[i] for i in rng.integers(0, len(COUNTRIES), size=N_ACCOUNTS)]
    owners = [OWNERS[i] for i in rng.integers(0, len(OWNERS), size=N_ACCOUNTS)]

    accounts = []
    signups: list[date] = []
    subscriptions = []
    changes = []
    ledger = []
    sub_counter = 0
    change_counter = 0

    for i in range(N_ACCOUNTS):
        n_subs = int(structure[i])
        if n_subs == 3:
            signup = random_date(rng, date(2025, 6, 1), date(2026, 2, 1))
        elif n_subs == 2:
            signup = random_date(rng, date(2025, 6, 1), date(2026, 5, 1))
        else:
            signup = random_date(rng, date(2025, 6, 1), date(2026, 11, 1))
        signups.append(signup)
        segment = segments[i]
        account_id = f"acc_{i:05d}"
        if segment == "smb":
            employees = int(rng.integers(5, 80))
        elif segment == "mid_market":
            employees = int(rng.integers(80, 500))
        else:
            employees = int(rng.integers(500, 5000))
        accounts.append(
            {
                "account_id": account_id,
                "account_name": fake.company(),
                "segment": segment,
                "industry": industries[i],
                "owner_name": owners[i],
                "employee_count": employees,
                "signup_at": _dt(signup),
                "acquisition_channel": channels[i],
                "country": countries[i],
            }
        )
        if n_subs == 0:
            continue
        spans = schedule_subscriptions(n_subs, signup, AS_OF, rng)
        account_changes = []
        for span_index, span in enumerate(spans):
            plan, mrr = initial_plan(segment, rng)
            interval = "year" if segment == "enterprise" and rng.random() < 0.7 else "month"
            sub_counter += 1
            subscription_id = f"sub_{sub_counter:05d}"
            change_counter += 1
            first = {
                "change_id": f"chg_{change_counter:06d}",
                "subscription_id": subscription_id,
                "account_id": account_id,
                "change_type": "new" if span_index == 0 else "reactivation",
                "prior_mrr_cents": 0,
                "new_mrr_cents": mrr,
                "prior_plan": "",
                "new_plan": plan,
                "effective_date": span["start"],
            }
            account_changes.append(first)
            if span["kind"] == "expansion":
                new_plan, new_mrr = shift_plan(plan, "up")
                change_type = "expansion"
            elif span["kind"] == "contraction":
                new_plan, new_mrr = shift_plan(plan, "down")
                change_type = "contraction"
            else:
                new_plan, new_mrr = plan, 0
                change_type = "churn"
            change_counter += 1
            second = {
                "change_id": f"chg_{change_counter:06d}",
                "subscription_id": subscription_id,
                "account_id": account_id,
                "change_type": change_type,
                "prior_mrr_cents": mrr,
                "new_mrr_cents": new_mrr,
                "prior_plan": plan,
                "new_plan": new_plan,
                "effective_date": span["second"],
            }
            account_changes.append(second)
            end_date = span["second"] if change_type == "churn" else None
            status = "canceled" if end_date else "active"
            current_mrr = 0 if status == "canceled" else new_mrr
            subscriptions.append(
                {
                    "subscription_id": subscription_id,
                    "account_id": account_id,
                    "status": status,
                    "plan": new_plan if status == "active" else plan,
                    "billing_interval": interval,
                    "start_date": span["start"],
                    "end_date": end_date,
                    "renewal_date": next_renewal(span["start"], interval, AS_OF) if status == "active" else None,
                    "mrr_cents": current_mrr if status == "active" else mrr,
                    "second_date": span["second"],
                    "mrr_before_cents": mrr,
                    "mrr_after_cents": new_mrr,
                    "second_kind": change_type,
                }
            )
        # Reactivation prior must follow the previous subscription's ending MRR (0 after churn).
        running = 0
        for change in account_changes:
            if change["change_type"] in ("new", "reactivation"):
                change["prior_mrr_cents"] = 0
            else:
                change["prior_mrr_cents"] = running
            running = change["new_mrr_cents"]
        ledger.extend(build_ledger_rows(account_id, account_changes, AS_OF))
        changes.extend(account_changes)

    if len(subscriptions) != 15_000 or len(changes) != 30_000:
        raise SystemExit(f"unexpected volume subs={len(subscriptions)} changes={len(changes)}")

    weights = np.array(
        [{"smb": 1.0, "mid_market": 3.0, "enterprise": 8.0}[s] for s in segments]
    )
    weights = weights / weights.sum()
    user_counts = rng.multinomial(N_USERS - N_ACCOUNTS, weights) + 1
    if int(user_counts.sum()) != N_USERS:
        raise SystemExit("user allocation failed")
    user_starts = np.zeros(N_ACCOUNTS, dtype=np.int64)
    user_starts[1:] = np.cumsum(user_counts[:-1])

    users = []
    user_ordinal = 0
    for i in range(N_ACCOUNTS):
        for offset in range(int(user_counts[i])):
            users.append(
                {
                    "user_id": f"usr_{user_ordinal:06d}",
                    "account_id": f"acc_{i:05d}",
                    "email": f"user{user_ordinal:06d}@example.test",
                    "full_name": fake.name(),
                    "role": "admin" if offset == 0 else "member",
                    "signup_at": _dt(signups[i] + timedelta(days=int(offset % 14))),
                    "channel": channels[i],
                    "is_primary": offset == 0,
                }
            )
            user_ordinal += 1

    _write_events(rng, signups, segments, user_counts, user_starts)
    _write_opportunities(rng, signups, segments, channels, owners)
    _write_invoices(rng, subscriptions)
    _write_visits(accounts)

    pq.write_table(pa.Table.from_pylist(accounts), DATA / "accounts.parquet")
    pq.write_table(pa.Table.from_pylist(users), DATA / "users.parquet")
    pq.write_table(pa.Table.from_pylist(changes), DATA / "subscription_changes.parquet")
    # Drop helper fields before writing subscriptions.
    sub_rows = []
    for sub in subscriptions:
        sub_rows.append(
            {
                "subscription_id": sub["subscription_id"],
                "account_id": sub["account_id"],
                "status": sub["status"],
                "plan": sub["plan"],
                "billing_interval": sub["billing_interval"],
                "start_date": sub["start_date"],
                "end_date": sub["end_date"],
                "renewal_date": sub["renewal_date"],
                "mrr_cents": sub["mrr_cents"],
            }
        )
    pq.write_table(pa.Table.from_pylist(sub_rows), DATA / "subscriptions.parquet")
    pq.write_table(pa.Table.from_pylist(ledger), DATA / "expected_revenue_monthly.parquet")

    manifest = {
        "seed": SEED,
        "as_of_date": AS_OF.isoformat(),
        "counts": {
            "accounts": len(accounts),
            "users": len(users),
            "events_base": N_EVENTS,
            "events_duplicate_rows": N_DUP_EVENTS,
            "events_total_rows": N_EVENTS + N_DUP_EVENTS,
            "events_late_rows": N_LATE_EVENTS,
            "opportunities": N_OPPS,
            "subscriptions": len(subscriptions),
            "subscription_changes": len(changes),
            "invoices": N_INVOICE_ROWS,
            "invoice_duplicate_extra_rows": N_DUP_INVOICES,
            "invoice_orphan_rows": N_ORPHAN_INVOICES,
            "ledger_rows": len(ledger),
        },
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n")
    metrics = [{"key": key, "value": str(value)} for key, value in _flat_manifest(manifest).items()]
    pq.write_table(pa.Table.from_pylist(metrics), DATA / "manifest_metrics.parquet")
    print(json.dumps(manifest["counts"], indent=2))
    return manifest


def _flat_manifest(manifest: dict) -> dict:
    flat = {"seed": manifest["seed"], "as_of_date": manifest["as_of_date"]}
    flat.update(manifest["counts"])
    return flat


def _write_events(rng, signups, segments, user_counts, user_starts) -> None:
    n = N_EVENTS
    acct_idx = rng.integers(0, N_ACCOUNTS, size=n)
    acct_idx[:N_ACCOUNTS] = np.arange(N_ACCOUNTS)
    picks = rng.random(n)
    user_offset = np.minimum(
        (picks * user_counts[acct_idx]).astype(np.int64),
        user_counts[acct_idx] - 1,
    )
    user_idx = user_starts[acct_idx] + user_offset
    signup64 = np.array([np.datetime64(s.isoformat(), "D") for s in signups])
    as_of64 = np.datetime64(AS_OF.isoformat(), "D")
    span = np.maximum(((as_of64 - signup64) / np.timedelta64(1, "D")).astype(np.int32), 1)
    offsets = (rng.random(n) * span[acct_idx]).astype(np.int32)
    occurred = signup64[acct_idx] + offsets.astype("timedelta64[D]")
    occurred = occurred + rng.integers(0, 24, size=n).astype("timedelta64[h]")
    type_idx = rng.integers(0, len(EVENT_TYPES), size=n)
    event_types = np.array(EVENT_TYPES, dtype=object)[type_idx]

    activation_p = {"smb": 0.58, "mid_market": 0.41, "enterprise": 0.24}
    order = np.argsort(acct_idx, kind="mergesort")
    sorted_accts = acct_idx[order]
    first = np.empty(n, dtype=bool)
    first[0] = True
    first[1:] = sorted_accts[1:] != sorted_accts[:-1]
    pos_of = np.empty(N_ACCOUNTS, dtype=np.int64)
    pos_of[sorted_accts[first]] = order[first]
    activated_within = 0
    for i in range(N_ACCOUNTS):
        roll = float(rng.random())
        pos = int(pos_of[i])
        if roll < activation_p[segments[i]]:
            days = int(rng.integers(0, 14))
            event_types[pos] = "activation_completed"
            occurred[pos] = signup64[i] + np.timedelta64(days, "D") + np.timedelta64(12, "h")
            activated_within += 1
        elif roll < activation_p[segments[i]] + 0.08:
            days = int(rng.integers(15, 40))
            event_types[pos] = "activation_completed"
            stamp = signup64[i] + np.timedelta64(days, "D")
            if stamp > as_of64:
                stamp = as_of64
            occurred[pos] = stamp + np.timedelta64(12, "h")

    event_ids = np.array([f"evt_{i:07d}" for i in range(n)], dtype=object)
    dup_at = rng.choice(n, size=N_DUP_EVENTS, replace=False)
    ingested = occurred + np.timedelta64(1, "h")

    def stack(ids, users, accts, types, occurred_at, ingested_at):
        return pa.table(
            {
                "event_id": pa.array(ids),
                "user_id": pa.array([f"usr_{int(u):06d}" for u in users]),
                "account_id": pa.array([f"acc_{int(a):05d}" for a in accts]),
                "event_type": pa.array(types),
                "occurred_at": pa.array(occurred_at.astype("datetime64[us]")),
                "ingested_at": pa.array(ingested_at.astype("datetime64[us]")),
            }
        )

    base = stack(event_ids, user_idx, acct_idx, event_types, occurred, ingested)
    dup = stack(
        event_ids[dup_at],
        user_idx[dup_at],
        acct_idx[dup_at],
        event_types[dup_at],
        occurred[dup_at],
        ingested[dup_at] + np.timedelta64(2, "h"),
    )
    pq.write_table(pa.concat_tables([base, dup]), DATA / "events.parquet")

    late_n = N_LATE_EVENTS
    late_accts = rng.integers(0, N_ACCOUNTS, size=late_n)
    late_users = user_starts[late_accts]
    late_ids = [f"evt_{n + i:07d}" for i in range(late_n)]
    late_occurred = np.array(
        [np.datetime64("2026-11-28T15:00:00") for _ in range(late_n)],
        dtype="datetime64[us]",
    )
    late_ingested = np.array(
        [np.datetime64("2026-12-03T15:00:00") for _ in range(late_n)],
        dtype="datetime64[us]",
    )
    late = pa.table(
        {
            "event_id": pa.array(late_ids),
            "user_id": pa.array([f"usr_{int(u):06d}" for u in late_users]),
            "account_id": pa.array([f"acc_{int(a):05d}" for a in late_accts]),
            "event_type": pa.array(["feature_used"] * late_n),
            "occurred_at": pa.array(late_occurred),
            "ingested_at": pa.array(late_ingested),
        }
    )
    pq.write_table(late, DATA / "events_late.parquet")
    (DATA / "activation_within_14d.txt").write_text(str(activated_within) + "\n")


def _write_opportunities(rng, signups, segments, channels, owners) -> None:
    stages = ["prospect", "qualified", "meeting", "proposal", "closed_won", "closed_lost"]
    probs = [0.12, 0.15, 0.13, 0.15, 0.25, 0.20]
    acct_idx = rng.integers(0, N_ACCOUNTS, size=N_OPPS)
    opps = []
    history = []
    hist_counter = 0
    for i in range(N_OPPS):
        account_i = int(acct_idx[i])
        stage = stages[int(rng.choice(len(stages), p=probs))]
        created = random_date(rng, signups[account_i], AS_OF)
        closed = stage in ("closed_won", "closed_lost")
        close_date = None
        if closed:
            close_date = random_date(rng, created, AS_OF)
        price = PRICES["scale" if segments[account_i] == "enterprise" else "growth"]
        amount = int(price * 12 * float(rng.uniform(0.8, 1.6)))
        opportunity_id = f"opp_{i:05d}"
        opps.append(
            {
                "opportunity_id": opportunity_id,
                "account_id": f"acc_{account_i:05d}",
                "stage": stage,
                "amount_cents": amount,
                "created_at": _dt(created),
                "close_date": close_date,
                "owner_name": owners[account_i],
                "acquisition_channel": channels[account_i],
            }
        )
        path = stages[: stages.index(stage) + 1]
        for step, name in enumerate(path):
            hist_counter += 1
            changed = created + timedelta(days=step * 3)
            if changed > AS_OF:
                changed = AS_OF
            history.append(
                {
                    "stage_event_id": f"ste_{hist_counter:07d}",
                    "opportunity_id": opportunity_id,
                    "account_id": f"acc_{account_i:05d}",
                    "stage": name,
                    "changed_at": _dt(changed),
                }
            )
    pq.write_table(pa.Table.from_pylist(opps), DATA / "opportunities.parquet")
    pq.write_table(pa.Table.from_pylist(history), DATA / "opportunity_stage_events.parquet")


def _mrr_on(sub: dict, day: date) -> int:
    if day >= sub["second_date"]:
        return 0 if sub["second_kind"] == "churn" else sub["mrr_after_cents"]
    return sub["mrr_before_cents"]


def _write_invoices(rng, subscriptions: list[dict]) -> None:
    target_legit = N_INVOICE_ROWS - N_ORPHAN_INVOICES - N_DUP_INVOICES
    rows = []
    seq = 0
    for sub in subscriptions:
        cursor = month_start(sub["start_date"])
        last_day = sub["end_date"] or AS_OF
        last = month_start(last_day)
        while cursor <= last and len(rows) < target_legit:
            amount = _mrr_on(sub, cursor)
            if amount > 0:
                if sub["billing_interval"] == "year" and cursor.month != sub["start_date"].month:
                    cursor = add_months(cursor, 1)
                    continue
                billed = amount * 12 if sub["billing_interval"] == "year" else amount
                seq += 1
                status = "paid"
                if cursor >= date(2026, 10, 1) and rng.random() < 0.08:
                    status = "failed"
                rows.append(
                    {
                        "invoice_id": f"inv_{seq:06d}",
                        "subscription_id": sub["subscription_id"],
                        "account_id": sub["account_id"],
                        "amount_cents": billed,
                        "billing_period_start": cursor,
                        "billing_period_end": add_months(cursor, 1) - timedelta(days=1),
                        "status": status,
                        "is_refund": False,
                        "is_orphan": False,
                    }
                )
                if len(rows) < target_legit and rng.random() < 0.02:
                    seq += 1
                    rows.append(
                        {
                            "invoice_id": f"inv_{seq:06d}",
                            "subscription_id": sub["subscription_id"],
                            "account_id": sub["account_id"],
                            "amount_cents": -min(billed, 500),
                            "billing_period_start": cursor,
                            "billing_period_end": add_months(cursor, 1) - timedelta(days=1),
                            "status": "refunded",
                            "is_refund": True,
                            "is_orphan": False,
                        }
                    )
            cursor = add_months(cursor, 1)

    while len(rows) < target_legit:
        sub = subscriptions[len(rows) % len(subscriptions)]
        seq += 1
        rows.append(
            {
                "invoice_id": f"inv_{seq:06d}",
                "subscription_id": sub["subscription_id"],
                "account_id": sub["account_id"],
                "amount_cents": 100,
                "billing_period_start": AS_OF.replace(day=1),
                "billing_period_end": AS_OF,
                "status": "paid",
                "is_refund": False,
                "is_orphan": False,
            }
        )

    legit_amount = sum(r["amount_cents"] for r in rows)
    duplicates = []
    for source in rows[:N_DUP_INVOICES]:
        copy = dict(source)
        duplicates.append(copy)
    orphans = []
    for i in range(N_ORPHAN_INVOICES):
        seq += 1
        orphans.append(
            {
                "invoice_id": f"inv_{seq:06d}",
                "subscription_id": f"sub_missing_{i:05d}",
                "account_id": "acc_00000",
                "amount_cents": 100,
                "billing_period_start": date(2026, 11, 1),
                "billing_period_end": date(2026, 11, 30),
                "status": "open",
                "is_refund": False,
                "is_orphan": True,
            }
        )
    all_rows = rows + duplicates + orphans
    if len(all_rows) != N_INVOICE_ROWS:
        raise SystemExit(f"invoice rows {len(all_rows)}")
    pq.write_table(pa.Table.from_pylist(all_rows), DATA / "invoices.parquet")
    (DATA / "legit_invoice_amount.txt").write_text(str(legit_amount) + "\n")


def _write_visits(accounts: list[dict]) -> None:
    counts: dict[tuple[date, str], int] = {}
    for account in accounts:
        signup = account["signup_at"].date()
        key = (month_start(signup), account["acquisition_channel"])
        counts[key] = counts.get(key, 0) + 1
    rows = []
    seq = 0
    for (month, channel), signups in sorted(counts.items()):
        visitors = max(signups, int(round(signups / VISIT_RATES[channel])))
        seq += 1
        rows.append(
            {
                "visit_id": f"vis_{seq:05d}",
                "month_start": month,
                "acquisition_channel": channel,
                "visitors": visitors,
                "signups": signups,
            }
        )
    pq.write_table(pa.Table.from_pylist(rows), DATA / "web_visits.parquet")


if __name__ == "__main__":
    generate()
