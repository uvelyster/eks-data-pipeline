"""실습용. 겹친 이벤트, 늦게 온 이벤트, 잘못된 이벤트를 일부러 스트림에 넣는다."""
import argparse
import json
from datetime import datetime, timedelta, timezone

from . import events

p = argparse.ArgumentParser()
p.add_argument("--duplicate", type=int, default=0, help="같은 이벤트를 두 번 보낼 개수")
p.add_argument("--late", type=int, default=0, help="하루 전에 일어난 이벤트 개수")
p.add_argument("--broken", type=int, default=0, help="형식이 깨진 이벤트 개수")
a = p.parse_args()
put = lambda data: events.kinesis().put_record(StreamName=events.STREAM, PartitionKey="inject", Data=data)
for i in range(a.duplicate):
    data = json.dumps(events.make("product_viewed", "inject-duplicate", 1 + i % 12)).encode()
    put(data), put(data)
for i in range(a.late):
    put(json.dumps(events.make("product_viewed", "inject-late", 1 + i % 12, at=datetime.now(timezone.utc) - timedelta(days=1))).encode())
for i in range(a.broken):
    put(b'{"event_id": "broken-%d", "event_type": ' % i)
print(f"겹침 {a.duplicate}개(보낸 수 {a.duplicate * 2}), 늦음 {a.late}개, 깨짐 {a.broken}개를 보냈습니다")
