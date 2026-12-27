"""RDS 접속. 비밀번호는 Secrets Manager 에서 읽고, 새 연결을 만들 때마다 확인해 비밀번호가 바뀌어도 따라간다."""
import json
import os
import time

import boto3
import psycopg
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

SCHEMA = """
CREATE TABLE IF NOT EXISTS products (
  id int PRIMARY KEY, name text NOT NULL, category text NOT NULL, price int NOT NULL);
CREATE TABLE IF NOT EXISTS orders (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, product_id int NOT NULL REFERENCES products,
  quantity int NOT NULL CHECK (quantity > 0), amount int NOT NULL,
  customer_id text NOT NULL, customer_name text NOT NULL, customer_email text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now());
"""
PRODUCTS = [
    (1, "머그컵", "주방", 12000), (2, "유리병", "주방", 9000), (3, "도마", "주방", 21000), (4, "공책", "문구", 3500),
    (5, "볼펜 세트", "문구", 8000), (6, "책상 정리함", "문구", 17000), (7, "담요", "생활", 26000), (8, "스탠드 조명", "생활", 39000),
    (9, "화분", "생활", 14000), (10, "물병", "운동", 19000), (11, "요가 매트", "운동", 32000), (12, "줄넘기", "운동", 7000),
]
_cached = (0, None)


def password():
    global _cached
    if "DB_SECRET_ARN" not in os.environ:
        return os.environ["DB_PASSWORD"]
    if time.time() - _cached[0] > 60:
        value = boto3.client("secretsmanager").get_secret_value(SecretId=os.environ["DB_SECRET_ARN"])["SecretString"]
        _cached = time.time(), json.loads(value)["password"]
    return _cached[1]


class Connection(psycopg.Connection):
    @classmethod
    def connect(cls, conninfo="", **kwargs):
        return super().connect(conninfo, **kwargs | {"password": password()})


def pool():
    return ConnectionPool(
        connection_class=Connection, min_size=1, max_size=5, open=False,
        kwargs={"host": os.environ["DB_HOST"], "dbname": os.getenv("DB_NAME", "shop"), "user": os.getenv("DB_USER", "postgres"),
                "sslmode": os.getenv("DB_SSLMODE", "require"), "connect_timeout": 5, "row_factory": dict_row})


def prepare(conn):
    """표와 상품을 만든다. 파드가 동시에 떠도 한 번만 하도록 잠근다."""
    conn.execute("SELECT pg_advisory_xact_lock(7)")
    conn.execute(SCHEMA)
    with conn.cursor() as cur:
        cur.executemany("INSERT INTO products VALUES (%s, %s, %s, %s) ON CONFLICT DO NOTHING", PRODUCTS)
