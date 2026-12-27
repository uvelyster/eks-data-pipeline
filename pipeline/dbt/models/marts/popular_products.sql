-- 지난 7일의 인기 상품. 본 것은 1점, 주문은 5점
select
  e.product_id,
  p.name,
  p.category,
  count_if(e.event_type = 'product_viewed') as views,
  count_if(e.event_type = 'order_created') as orders,
  sum(case e.event_type when 'order_created' then 5 else 1 end) as score
from {{ ref('stg_events') }} e
join {{ source('raw', 'products') }} p on p.id = e.product_id
where e.event_date >= date_format(current_timestamp at time zone 'UTC' - interval '7' day, '%Y-%m-%d')
group by 1, 2, 3
