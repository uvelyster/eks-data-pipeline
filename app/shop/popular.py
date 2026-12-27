"""인기 상품. DynamoDB 표 하나에 시간대별 실시간 점수(now#시각)와 파이프라인이 만든 하루 단위 순위(daily)를 함께 둔다."""
import os
import time
from datetime import datetime, timezone

import boto3
from boto3.dynamodb.conditions import Key

TABLE = os.getenv("POPULAR_TABLE")
POINTS = {"product_viewed": 1, "order_created": 5}
_table = None


def table():
    global _table
    if not _table:
        _table = boto3.resource("dynamodb").Table(TABLE)
    return _table


def this_hour():
    return "now#" + datetime.now(timezone.utc).strftime("%Y-%m-%dT%H")


def add(scores):
    """{상품 번호: 점수} 를 지금 시간대에 더한다. 이틀 뒤에는 DynamoDB 가 지운다."""
    for product_id, points in scores.items():
        table().update_item(
            Key={"window": this_hour(), "product_id": product_id},
            UpdateExpression="ADD score :p SET expires_at = if_not_exists(expires_at, :t)",
            ExpressionAttributeValues={":p": points, ":t": int(time.time()) + 172800})


def top(window, limit=5):
    if not TABLE:
        return []
    rows = table().query(KeyConditionExpression=Key("window").eq(window))["Items"]
    rows.sort(key=lambda r: (-r["score"], r["product_id"]))
    return [{"product_id": int(r["product_id"]), "score": int(r["score"])} for r in rows[:limit]]
