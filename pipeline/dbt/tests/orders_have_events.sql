{{ config(severity='warn') }}
-- 어제 주문했는데 이벤트가 없는 것. 상점이 이벤트를 못 보내면 생긴다. 매출은 맞으므로 멈추지 않고 알리기만 한다
select o.id
from {{ source('raw', 'orders') }} o
left join {{ ref('stg_events') }} e on e.order_id = o.id and e.event_type = 'order_created'
where date(o.created_at) = date(current_timestamp at time zone 'UTC' - interval '1' day)
  and e.event_id is null
