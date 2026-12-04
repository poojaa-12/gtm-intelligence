select *
from {{ ref('int_activation_events') }}
where activated_within_14d
    and days_to_activate > 14
