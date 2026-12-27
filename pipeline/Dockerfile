# dbt-athena 가 쓰는 mmh3 에 3.13 용 설치 파일이 없어 3.12 를 쓴다
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY export.py publish.py ./
COPY dbt dbt
ENV PYTHONUNBUFFERED=1 HOME=/tmp DBT_PROJECT_DIR=/app/dbt DBT_PROFILES_DIR=/app/dbt DBT_TARGET_PATH=/tmp/target DBT_LOG_PATH=/tmp/logs \
    DBT_SEND_ANONYMOUS_USAGE_STATS=false DBT_USE_COLORS=false
USER 10001
