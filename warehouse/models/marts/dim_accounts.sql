with current_sub as (
    select
        account_id,
        subscription_id,
        status,
        plan,
        billing_interval,
        start_date,
        end_date,
        renewal_date,
        mrr_cents
    from {{ ref('stg_subscriptions') }}
    qualify row_number() over (
        partition by account_id
        order by case when status = 'active' then 0 else 1 end, start_date desc
    ) = 1
),
current_mrr as (
    select account_id, ending_mrr_cents
    from {{ ref('int_revenue_movements') }}
    where month_start = cast('{{ var("as_of_date") }}' as date)
),
last_activity as (
    select account_id, max(occurred_at) as last_activity_at
    from {{ ref('int_deduped_events') }}
    group by 1
)

select
    i.account_id,
    i.account_name,
    i.segment,
    i.industry,
    i.owner_name,
    i.employee_count,
    i.signup_at,
    i.acquisition_channel,
    i.country,
    i.primary_user_id,
    i.primary_email,
    coalesce(s.plan, 'none') as plan,
    s.subscription_id,
    s.status as subscription_status,
    s.billing_interval,
    s.renewal_date,
    coalesce(m.ending_mrr_cents, 0)::bigint as current_mrr_cents,
    act.activated_at,
    coalesce(act.activated_within_14d, false) as activated_within_14d,
    act.days_to_activate,
    la.last_activity_at
from {{ ref('int_account_identity') }} as i
left join current_sub as s
    on i.account_id = s.account_id
left join current_mrr as m
    on i.account_id = m.account_id
left join {{ ref('int_activation_events') }} as act
    on i.account_id = act.account_id
left join last_activity as la
    on i.account_id = la.account_id
