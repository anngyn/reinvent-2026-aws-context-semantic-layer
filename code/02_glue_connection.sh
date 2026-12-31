#!/usr/bin/env bash
# Turns on Glue auto-discovery, creates the ingestion role that AWS Glue uses
# to send catalog metadata to AWS Context, and creates the GLUE_DATA_CATALOG
# connection. Region: us-east-1.
set -euo pipefail
export AWS_REGION=${AWS_REGION:-us-east-1}
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
HERE=$(cd "$(dirname "$0")" && pwd)
render() { sed -e "s/ACCOUNT_ID/$ACCOUNT_ID/g" -e "s/REGION/$AWS_REGION/g" "$HERE/iam/$1"; }

# 1. AWS Glue sends metadata to AWS Context only when auto-discovery is on.
aws glue put-catalog-discovery --mode OPTED_IN
until [ "$(aws glue get-catalog-discovery --query Mode --output text)" = "OPTED_IN" ]; do sleep 5; done

# 2. Ingestion role, assumed by glue.amazonaws.com.
aws iam create-role --role-name wsctx-glue-ingestion-role \
  --assume-role-policy-document "$(render glue-ingestion-trust.json)" --query Role.Arn --output text
aws iam put-role-policy --role-name wsctx-glue-ingestion-role --policy-name ingest \
  --policy-document "$(render glue-ingestion-policy.json)"
sleep 10   # let the new role propagate before AWS Context validates PassRole

# 3. The connection. No accessConfig, so queries run with the caller's own credentials.
aws context create-connection --cli-input-json "{
  \"name\": \"wsctx-glue-lending\",
  \"dataSource\": {\"type\": \"GLUE_DATA_CATALOG\",
                   \"location\": {\"arn\": \"arn:aws:glue:$AWS_REGION:$ACCOUNT_ID:catalog\"}},
  \"scope\": {\"selectors\": [{\"path\": [{\"level\": \"glueService\", \"id\": \"GLUE\"}]}]},
  \"ingestionConfig\": {\"roleArn\": \"arn:aws:iam::$ACCOUNT_ID:role/wsctx-glue-ingestion-role\"}
}" --query '{id:id,status:status,subStatus:subStatus}'
