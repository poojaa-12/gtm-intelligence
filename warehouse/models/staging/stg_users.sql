select
    user_id,
    account_id,
    email,
    full_name,
    role,
    signup_at,
    channel,
    is_primary
from {{ source('gtm_raw', 'users') }}
