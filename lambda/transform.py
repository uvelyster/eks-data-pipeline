"""Firehose 가 레이크에 쓰기 전에 부르는 함수. 개인정보를 빼고, 형식이 잘못된 이벤트는 오류 폴더로 보낸다."""
import base64
import json
from datetime import datetime, timezone

# 레이크에 남길 열. 여기에 없는 것(customer_name, customer_email 등)은 모두 버린다
TEXT = ("event_id", "event_type", "event_date", "occurred_at", "customer_id")
NUMBER = ("product_id", "order_id", "quantity", "amount")
TYPES = {"product_viewed", "order_created"}


def clean(raw, now):
    event = json.loads(raw)
    if event["event_type"] not in TYPES:
        raise ValueError("모르는 이벤트")
    datetime.strptime(event["occurred_at"], "%Y-%m-%d %H:%M:%S.%f")
    if event["occurred_at"][:10] != event["event_date"]:
        raise ValueError("날짜가 다름")
    row = {k: str(event[k]) for k in TEXT}
    row |= {k: int(event[k]) for k in NUMBER if event.get(k) is not None}
    if "product_id" not in row:
        raise ValueError("상품 번호 없음")
    return row | {"received_at": now}


def handler(event, _context):
    now, out, failed = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S.%f")[:-3], [], 0
    for record in event["records"]:
        try:
            data = json.dumps(clean(base64.b64decode(record["data"]), now), ensure_ascii=False).encode()
            out.append({"recordId": record["recordId"], "result": "Ok", "data": base64.b64encode(data).decode()})
        except (ValueError, KeyError, TypeError):
            failed += 1
            out.append({"recordId": record["recordId"], "result": "ProcessingFailed", "data": record["data"]})
    print(json.dumps({"records": len(out), "failed": failed}))
    return {"records": out}
