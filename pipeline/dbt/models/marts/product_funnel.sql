-- 상품을 본 손님 가운데 몇 명이 그날 샀는지
with daily as (
  select event_date, product_id, customer_id,
    max(case when event_type = 'product_viewed' then 1 else 0 end) as viewed,
    max(case when event_type = 'order_created' then 1 else 0 end) as bought
  from {{ ref('stg_events') }}
  group by 1, 2, 3
)
select
  d.event_date,
  p.name,
  p.category,
  sum(d.viewed) as viewers,
  sum(d.viewed * d.bought) as buyers,
  round(100.0 * sum(d.viewed * d.bought) / nullif(sum(d.viewed), 0), 1) as buy_rate
from daily d
join {{ source('raw', 'products') }} p on p.id = d.product_id
group by 1, 2, 3
