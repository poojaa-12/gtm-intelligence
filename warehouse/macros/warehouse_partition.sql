{% macro warehouse_partition(field) %}
  {% if target.type == 'bigquery' %}
    {{ config(partition_by={'field': field, 'data_type': 'date'}, cluster_by=['account_id']) }}
  {% endif %}
{% endmacro %}
