-- 주문 금액이 수량 곱하기 가격과 다르면 실패한다
select o.id, o.amount, p.price, o.quantity
from {{ source('raw', 'orders') }} o
join {{ source('raw', 'products') }} p on p.id = o.product_id
where o.amount <> p.price * o.quantity or o.quantity < 1
