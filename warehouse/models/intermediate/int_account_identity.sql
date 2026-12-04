select
    a.account_id,
    a.account_name,
    a.segment,
    a.industry,
    a.owner_name,
    a.employee_count,
    a.signup_at,
    a.acquisition_channel,
    a.country,
    u.user_id as primary_user_id,
    u.email as primary_email
from {{ ref('stg_accounts') }} as a
left join {{ ref('stg_users') }} as u
    on a.account_id = u.account_id
    and u.is_primary
