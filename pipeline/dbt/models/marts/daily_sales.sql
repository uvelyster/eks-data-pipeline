-- 한국 날짜와 분류로 나눈 매출. 돈은 이벤트가 아니라 RDS 의 주문으로 센다
select
  date(cast(o.created_at as timestamp(6)) + interval '9' hour) as sales_date,
  p.category,
  count(*) as orders,
  sum(o.quantity) as quantity,
  sum(cast(o.amount as bigint)) as amount
from {{ source('raw', 'orders') }} o
join {{ source('raw', 'products') }} p on p.id = o.product_id
group by 1, 2
