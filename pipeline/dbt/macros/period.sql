{# 이번에 다룰 날짜의 범위. 늦게 온 이벤트를 담으려고 이틀 전부터 다시 본다 #}
{% macro in_period(column) -%}
  {%- if var('from_date') -%}
    {{ column }} between '{{ var("from_date") }}' and '{{ var("to_date") or var("from_date") }}'
  {%- else -%}
    {{ column }} >= date_format(current_timestamp at time zone 'UTC' - interval '2' day, '%Y-%m-%d')
  {%- endif -%}
{%- endmacro %}
