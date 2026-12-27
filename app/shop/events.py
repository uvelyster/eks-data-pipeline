"""이벤트 모양과 Kinesis 로 보내기. STREAM_NAME 이 없으면 보내지 않는다(스트림을 만들기 전 단계)."""
import json
import logging
import os
import uuid
from datetime import datetime, timezone

import boto3
from botocore.config import Config

STREAM = os.getenv("STREAM_NAME")
logger = logging.getLogger("events")
_client = None


def kinesis():
    global _client
    if not _client:
        _client = boto3.client("kinesis", config=Config(connect_timeout=2, read_timeout=2, retries={"total_max_attempts": 3}))
    return _client


def make(event_type, customer_id, product_id, at=None, **more):
    """한 줄이 표의 한 줄이 되도록 중첩하지 않은 모양으로 만든다. event_date 는 레이크에서 폴더를 나누는 날짜(UTC)."""
    at = at or datetime.now(timezone.utc)
    return {"event_id": str(uuid.uuid4()), "event_type": event_type, "event_date": at.strftime("%Y-%m-%d"),
            "occurred_at": at.strftime("%Y-%m-%d %H:%M:%S.%f")[:-3], "customer_id": customer_id, "product_id": product_id} | more


def send(event):
    """보냈으면 True. 이벤트를 못 보내도 손님의 요청은 성공시킨다."""
    if not STREAM:
        return False
    try:
        kinesis().put_record(StreamName=STREAM, PartitionKey=event["customer_id"], Data=json.dumps(event, ensure_ascii=False).encode())
        return True
    except Exception as e:
        logger.error("event not sent id=%s type=%s error=%s", event["event_id"], event["event_type"], e)
        return False
