select
    visit_id,
    month_start,
    acquisition_channel,
    visitors,
    signups
from {{ source('gtm_raw', 'web_visits') }}
