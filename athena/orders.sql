CREATE EXTERNAL TABLE IF NOT EXISTS data_lab_raw.orders (
  id bigint, product_id int, quantity int, amount int, customer_id string, created_at timestamp)
STORED AS PARQUET
LOCATION 's3://${BUCKET}/raw/orders/'
