# 모든 페이지가 같은 이름을 쓰도록 한곳에 둔다. 새 터미널을 열 때마다: source env.sh
export AWS_REGION=ap-northeast-2 AWS_DEFAULT_REGION=ap-northeast-2 AWS_PAGER=""
export NAME=data-lab
export ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
export BUCKET=$NAME-$ACCOUNT
export REGISTRY=$ACCOUNT.dkr.ecr.$AWS_REGION.amazonaws.com
export ROLE_PREFIX=arn:aws:iam::$ACCOUNT:role/eksctl-$NAME
export TAG=v1

# 파일 안의 ${이름} 을 위의 값으로 바꿔 출력한다. 적힌 이름만 바꾸므로 다른 $ 는 그대로 남는다
render() {
  envsubst '${AWS_REGION} ${ACCOUNT} ${BUCKET} ${REGISTRY} ${ROLE_PREFIX} ${TAG} ${DB_HOST} ${DB_SECRET_ARN}
    ${CLUSTER_CA} ${CLUSTER_ENDPOINT} ${ALLOWED_CIDRS} ${JOB} ${COMMAND}' < "$1"
}

# Athena 에 SQL 을 보내고, 끝날 때까지 기다렸다가 결과를 표로 보여 준다: q "SELECT 1"
q() {
  local id state
  id=$(aws athena start-query-execution --work-group $NAME --query-string "$1" --query QueryExecutionId --output text) || return 1
  while :; do
    state=$(aws athena get-query-execution --query-execution-id $id --query QueryExecution.Status.State --output text)
    case $state in
      SUCCEEDED) break ;;
      FAILED|CANCELLED)
        aws athena get-query-execution --query-execution-id $id --query QueryExecution.Status.StateChangeReason --output text; return 1 ;;
    esac
    sleep 1
  done
  aws athena get-query-results --query-execution-id $id --output json \
    | jq -r '.ResultSet.Rows[] | [(.Data // [])[] | .VarCharValue // "-"] | @tsv' | column -t -s $'\t'
}
