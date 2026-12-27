{{ config(
    materialized='incremental',
    incremental_strategy='merge',
    unique_key='event_id',
    table_type='iceberg',
    format='parquet',
    partitioned_by=['event_date']
) }}
-- 같은 event_id 는 먼저 도착한 것 하나만 남긴다
with ranked as (
  select *, row_number() over (partition by event_id order by received_at) as copy
  from {{ source('raw', 'events') }}
  {% if is_incremental() or var('from_date') %}
  where {{ in_period('event_date') }}
  {% endif %}
)
select
  event_id,
  event_type,
  cast(occurred_at as timestamp(6)) as occurred_at,
  customer_id,
  product_id,
  order_id,
  quantity,
  amount,
  cast(received_at as timestamp(6)) as received_at,
  event_date
from ranked
where copy = 1
