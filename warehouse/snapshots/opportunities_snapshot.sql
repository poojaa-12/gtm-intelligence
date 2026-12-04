{% snapshot opportunities_snapshot %}
{{ config(
    target_schema='snapshots',
    unique_key='opportunity_id',
    strategy='check',
    check_cols=['stage', 'amount_cents']
) }}
select * from {{ ref('stg_opportunities') }}
{% endsnapshot %}
