"""Athena 의 인기 상품 순위를 상점이 읽는 DynamoDB 표로 옮긴다."""
import os
import time

import boto3
from boto3.dynamodb.conditions import Key


def query(sql):
    athena = boto3.client("athena")
    qid = athena.start_query_execution(QueryString=sql, WorkGroup=os.environ["WORK_GROUP"])["QueryExecutionId"]
    while (state := athena.get_query_execution(QueryExecutionId=qid)["QueryExecution"]["Status"])["State"] in ("QUEUED", "RUNNING"):
        time.sleep(1)
    if state["State"] != "SUCCEEDED":
        raise RuntimeError(state.get("StateChangeReason", state["State"]))
    rows = [[c.get("VarCharValue") for c in r["Data"]] for p in athena.get_paginator("get_query_results").paginate(QueryExecutionId=qid)
            for r in p["ResultSet"]["Rows"]]
    return [dict(zip(rows[0], r)) for r in rows[1:]]


def main():
    rows = query("SELECT product_id, score FROM data_lab.popular_products ORDER BY score DESC LIMIT 20")
    if not rows:
        raise SystemExit("popular_products 가 비어 있습니다. 어제 순위를 그대로 둡니다")
    table = boto3.resource("dynamodb").Table(os.environ["POPULAR_TABLE"])
    old = table.query(KeyConditionExpression=Key("window").eq("daily"))["Items"]
    fresh = {r["product_id"] for r in rows}
    with table.batch_writer() as batch:
        for r in rows:
            batch.put_item(Item={"window": "daily", "product_id": r["product_id"], "score": int(r["score"])})
        for r in old:
            if r["product_id"] not in fresh:
                batch.delete_item(Key={"window": "daily", "product_id": r["product_id"]})
    print(f"인기 상품 {len(rows)}개를 옮겼습니다")


if __name__ == "__main__":
    main()
