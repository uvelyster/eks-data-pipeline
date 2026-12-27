# EKS 데이터 파이프라인

온라인 상점의 주문과 클릭 기록을 AWS 서비스로 모으고, 다듬고, 다시 서비스에 쓰는 실습의 코드입니다.

흐름: 상점 앱(EKS) → Kinesis Data Streams → Data Firehose → S3의 Iceberg 표(Glue Data Catalog) → Step Functions가 띄우는 EKS Job(dbt, Athena) → 인기 상품 화면, 매출 대시보드

아직 코드는 없습니다. 실습을 검증하면서 단계별로 채웁니다.
