CREATE EXTERNAL TABLE IF NOT EXISTS data_lab_raw.products (
  id int, name string, category string, price int)
STORED AS PARQUET
LOCATION 's3://${BUCKET}/raw/products/'
