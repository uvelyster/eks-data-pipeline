# EKS 데이터 파이프라인

온라인 상점의 주문과 클릭 기록을 AWS 서비스로 모으고, 다듬고, 다시 서비스에 쓰는 실습의 코드입니다. 설명과 명령은 노션 실습 페이지에 있습니다.

흐름: 상점 앱(EKS) → Kinesis Data Streams → Data Firehose(Lambda로 개인정보 제거) → S3의 Iceberg 표(Glue Data Catalog) → Step Functions가 띄우는 EKS Job(dbt, Athena) → 인기 상품 화면, 매출 대시보드

> 상태: 초안입니다. 컨테이너와 SQL은 로컬(moto, PostgreSQL, Trino)에서 확인했고, 실제 AWS에서는 아직 실행하지 않았습니다.

## 폴더

| 위치 | 내용 | 쓰는 단계 |
| --- | --- | --- |
| `env.sh` | 리소스 이름과 `render`, `q` 함수. 터미널을 열 때마다 `source env.sh` | 전체 |
| `cluster.yaml` | eksctl 클러스터 설정 | 2 |
| `app/` | 상점, 이벤트 소비자, 가짜 손님 | 3, 4, 8 |
| `k8s/` | 쿠버네티스 매니페스트. `render 파일 \| kubectl apply -f -` | 3~9 |
| `iam/` | 역할마다 붙이는 정책. `render`로 계정 번호를 채운다 | 전체 |
| `lambda/` | 레이크에 쌓기 전에 개인정보를 빼는 함수 | 5 |
| `athena/` | 원본 표를 만드는 SQL | 5, 6 |
| `pipeline/` | RDS 내보내기, dbt 모델과 검사, 인기 상품 옮기기 | 6, 7, 8 |
| `aws/` | Firehose와 Step Functions 정의 | 5, 7 |
| `grafana/` | Grafana Helm 값과 대시보드 | 8 |
| `tests/` | 작업용 서버와 같은 도구가 든 이미지 | - |

## 주의

- 켜 둔 시간만큼 요금이 나옵니다. 실습이 끝나면 10단계의 정리까지 진행합니다.
- 비밀번호는 RDS가 만들어 Secrets Manager에 넣습니다. 저장소, 이미지, 매니페스트에는 비밀 값을 적지 않습니다.
