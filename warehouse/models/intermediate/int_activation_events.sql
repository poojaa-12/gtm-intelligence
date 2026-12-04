select
    e.account_id,
    min(e.occurred_at) as activated_at,
    date_diff('day', min(a.signup_at), min(e.occurred_at)) as days_to_activate,
    date_diff('day', min(a.signup_at), min(e.occurred_at)) <= 14 as activated_within_14d
from {{ ref('int_deduped_events') }} as e
inner join {{ ref('stg_accounts') }} as a
    on e.account_id = a.account_id
where e.event_type = 'activation_completed'
group by e.account_id
