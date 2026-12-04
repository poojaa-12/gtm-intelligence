select
    account_id,
    account_name,
    segment,
    industry,
    owner_name,
    employee_count,
    signup_at,
    acquisition_channel,
    country
from {{ source('gtm_raw', 'accounts') }}
