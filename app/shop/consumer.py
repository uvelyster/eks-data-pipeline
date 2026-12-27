"""Kinesis 를 읽어 인기 상품 점수를 실시간으로 더한다.

샤드 하나는 한 파드만 읽어야 한다. 누가 어느 샤드를 읽는지와 어디까지 읽었는지를 DynamoDB 의 임대표에 적는다.
파드가 죽으면 임대가 끝나고(LEASE 초) 다른 파드가 그 자리부터 이어 읽는다.
"""
import json
import logging
import math
import os
import signal
import socket
import time
from collections import Counter

import boto3
from botocore.exceptions import ClientError

from . import popular

STREAM, LEASES = os.environ["STREAM_NAME"], os.environ["LEASE_TABLE"]
LEASE = int(os.getenv("LEASE_SECONDS", "30"))
ME = os.getenv("HOSTNAME", socket.gethostname())
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("consumer")


class Leases:
    def __init__(self, table):
        self.table, self.mine = table, {}

    def _set(self, shard, expression, values, condition):
        """조건이 맞을 때만 쓴다. 다른 파드가 먼저 가져갔으면 None."""
        try:
            return self.table.update_item(Key={"id": shard}, UpdateExpression=expression, ExpressionAttributeValues=values,
                                          ConditionExpression=condition, ReturnValues="ALL_NEW")["Attributes"]
        except ClientError as e:
            if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
                return None
            raise

    def balance(self, shards):
        """살아 있는 파드끼리 샤드를 고르게 나눈다."""
        now = int(time.time())
        self.table.put_item(Item={"id": f"worker#{ME}", "until": now + LEASE, "expires_at": now + 86400})
        rows = {r["id"]: r for r in self.table.scan(ConsistentRead=True)["Items"]}
        workers = sum(1 for k, r in rows.items() if k.startswith("worker#") and r["until"] > now)
        todo = [s for s in shards if not rows.get(s, {}).get("finished")]
        share = math.ceil(len(todo) / max(workers, 1))
        for shard in list(self.mine):
            if not self._set(shard, "SET lease_until = :u", {":u": now + LEASE, ":me": ME}, "lease_owner = :me"):
                logger.warning("lost shard=%s", shard)
                del self.mine[shard]
        for shard in sorted(self.mine)[share:]:
            self.release(shard)
        for shard in todo:
            if len(self.mine) >= share:
                break
            if shard in self.mine or rows.get(shard, {}).get("lease_until", 0) > now:
                continue
            row = self._set(shard, "SET lease_owner = :me, lease_until = :u", {":me": ME, ":u": now + LEASE, ":now": now},
                            "attribute_not_exists(lease_until) OR lease_until <= :now")
            if row:
                self.mine[shard] = {"after": row.get("checkpoint"), "iterator": None}
                logger.info("took shard=%s after=%s", shard, row.get("checkpoint"))

    def checkpoint(self, shard, sequence, finished=False):
        done = self._set(shard, "SET checkpoint = :c, finished = :f", {":c": sequence, ":f": finished, ":me": ME}, "lease_owner = :me")
        if not done:
            self.mine.pop(shard, None)

    def release(self, shard):
        self._set(shard, "SET lease_until = :zero", {":zero": 0, ":me": ME}, "lease_owner = :me")
        self.mine.pop(shard, None)
        logger.info("released shard=%s", shard)


def scores(records):
    out, bad = Counter(), 0
    for r in records:
        try:
            e = json.loads(r["Data"])
            out[int(e["product_id"])] += popular.POINTS.get(e["event_type"], 0)
        except (ValueError, KeyError, TypeError):
            bad += 1
    return {str(k): v for k, v in out.items() if v}, bad


def read(kinesis, leases, shard):
    state = leases.mine[shard]
    if not state["iterator"]:
        start = ({"ShardIteratorType": "AFTER_SEQUENCE_NUMBER", "StartingSequenceNumber": state["after"]} if state["after"]
                 else {"ShardIteratorType": "TRIM_HORIZON"})
        state["iterator"] = kinesis.get_shard_iterator(StreamName=STREAM, ShardId=shard, **start)["ShardIterator"]
    try:
        got = kinesis.get_records(ShardIterator=state["iterator"], Limit=1000)
    except (kinesis.exceptions.ExpiredIteratorException, kinesis.exceptions.ProvisionedThroughputExceededException) as e:
        logger.warning("read again shard=%s error=%s", shard, type(e).__name__)
        state["iterator"] = None
        return
    if got["Records"]:
        found, bad = scores(got["Records"])
        popular.add(found)
        state["after"] = got["Records"][-1]["SequenceNumber"]
        leases.checkpoint(shard, state["after"])
        logger.info("read shard=%s records=%s bad=%s behind_ms=%s", shard, len(got["Records"]), bad, got.get("MillisBehindLatest"))
    state["iterator"] = got.get("NextShardIterator")
    if not state["iterator"] and shard in leases.mine:  # 나뉘거나 합쳐져 닫힌 샤드를 끝까지 읽었다
        leases.checkpoint(shard, state["after"] or "none", finished=True)
        leases.release(shard)


def main():
    stop = []
    for s in (signal.SIGTERM, signal.SIGINT):
        signal.signal(s, lambda *_: stop.append(1))
    kinesis, leases, last = boto3.client("kinesis"), Leases(boto3.resource("dynamodb").Table(LEASES)), 0
    logger.info("start name=%s stream=%s", ME, STREAM)
    while not stop:
        if time.time() - last > LEASE / 3:
            shards = [s["ShardId"] for page in kinesis.get_paginator("list_shards").paginate(StreamName=STREAM) for s in page["Shards"]]
            leases.balance(shards)
            last = time.time()
        for shard in list(leases.mine):
            read(kinesis, leases, shard)
        time.sleep(1)
    for shard in list(leases.mine):
        leases.release(shard)
    leases.table.delete_item(Key={"id": f"worker#{ME}"})


if __name__ == "__main__":
    main()
