"""RDS 의 상품과 주문을 S3 에 parquet 파일로 옮긴다. 구매자의 이름과 메일은 처음부터 읽지 않는다."""
import json
import os

import boto3
import psycopg
import pyarrow as pa
import pyarrow.parquet as pq

QUERIES = {
    "products": ("SELECT id, name, category, price FROM products ORDER BY id",
                 [("id", pa.int32()), ("name", pa.string()), ("category", pa.string()), ("price", pa.int32())]),
    "orders": ("SELECT id, product_id, quantity, amount, customer_id, created_at AT TIME ZONE 'UTC' FROM orders ORDER BY id",
               [("id", pa.int64()), ("product_id", pa.int32()), ("quantity", pa.int32()), ("amount", pa.int32()),
                ("customer_id", pa.string()), ("created_at", pa.timestamp("ms"))]),
}


def password():
    if "DB_SECRET_ARN" not in os.environ:
        return os.environ["DB_PASSWORD"]
    return json.loads(boto3.client("secretsmanager").get_secret_value(SecretId=os.environ["DB_SECRET_ARN"])["SecretString"])["password"]


def main():
    s3, bucket = boto3.client("s3"), os.environ["BUCKET"]
    with psycopg.connect(host=os.environ["DB_HOST"], dbname="shop", user=os.getenv("DB_USER", "postgres"), password=password(),
                         sslmode=os.getenv("DB_SSLMODE", "require"), connect_timeout=10) as conn:
        conn.isolation_level = psycopg.IsolationLevel.REPEATABLE_READ  # 두 표를 같은 순간의 모습으로 읽는다
        conn.read_only = True
        for name, (sql, columns) in QUERIES.items():
            schema, path, count = pa.schema(columns), f"/tmp/{name}.parquet", 0
            with conn.cursor(name=name) as cur, pq.ParquetWriter(path, schema) as out:
                cur.execute(sql)
                while rows := cur.fetchmany(10000):
                    out.write_table(pa.table([pa.array(c, f.type) for c, f in zip(zip(*rows), schema)], schema=schema))
                    count += len(rows)
            s3.upload_file(path, bucket, f"raw/{name}/{name}.parquet")  # 같은 이름으로 덮어써 다시 실행해도 결과가 같다
            print(f"{name}: {count}줄")


if __name__ == "__main__":
    main()
