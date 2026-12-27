CREATE TABLE data_lab_raw.events (
  event_id string, event_type string, occurred_at string, customer_id string,
  product_id int, order_id bigint, quantity int, amount int,
  received_at string, event_date string)
PARTITIONED BY (event_date)
LOCATION 's3://${BUCKET}/lake/raw/events/'
TBLPROPERTIES ('table_type' = 'ICEBERG', 'format' = 'parquet')
