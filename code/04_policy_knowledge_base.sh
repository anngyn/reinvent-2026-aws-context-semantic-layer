#!/usr/bin/env bash
# Puts the policy document behind an Amazon Bedrock managed knowledge base,
# connects the knowledge base to AWS Context, maps it into the Agent Context
# with the Business Process ontology, and then syncs it.
# Order matters: the knowledge base sends content to AWS Context when a data
# source syncs, so bind the connection first and sync last.
set -euo pipefail
export AWS_REGION=${AWS_REGION:-us-east-1}
AC=${AC:?set AC to the agent context id}
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
BUCKET=wsctx-data-$ACCOUNT_ID-$AWS_REGION
HERE=$(cd "$(dirname "$0")" && pwd)
render() { sed -e "s/ACCOUNT_ID/$ACCOUNT_ID/g" -e "s/REGION/$AWS_REGION/g" \
               -e "s/BUCKET/$BUCKET/g" -e "s/KB_ID/${KB_ID:-}/g" "$HERE/iam/$1"; }
wait_for() { # wait_for "<command>" <wanted> 
  local start=$(date +%s) s
  while s=$(eval "$1"); [ "$s" != "$2" ]; do
    echo "  $(( $(date +%s) - start ))s $s"; case "$s" in FAILED|*FAIL*) exit 1;; esac; sleep 10; done
  echo "  $(( $(date +%s) - start ))s $s"; }

# 1. Knowledge base service role (Bedrock reads s3://BUCKET/policies/).
aws iam create-role --role-name wsctx-kb-service-role \
  --assume-role-policy-document "$(render kb-service-trust.json)" --query Role.Arn --output text
aws iam put-role-policy --role-name wsctx-kb-service-role --policy-name s3-read \
  --policy-document "$(render kb-service-policy.json)"
sleep 10

# 2. Managed knowledge base with a managed embedding model, and an S3 data source.
KB_ID=$(aws bedrock-agent create-knowledge-base --name wsctx-policies \
  --role-arn "arn:aws:iam::$ACCOUNT_ID:role/wsctx-kb-service-role" \
  --knowledge-base-configuration '{"type":"MANAGED","managedKnowledgeBaseConfiguration":{"embeddingModelType":"MANAGED"}}' \
  --query knowledgeBase.knowledgeBaseId --output text)
echo "knowledge base: $KB_ID"
wait_for "aws bedrock-agent get-knowledge-base --knowledge-base-id $KB_ID --query knowledgeBase.status --output text" ACTIVE

DS_ID=$(aws bedrock-agent create-data-source --knowledge-base-id "$KB_ID" --name wsctx-policies-s3 \
  --data-deletion-policy DELETE --data-source-configuration "{
    \"type\": \"MANAGED_KNOWLEDGE_BASE_CONNECTOR\",
    \"managedKnowledgeBaseConnectorConfiguration\": {
      \"connectorParameters\": {
        \"type\": \"S3\", \"version\": \"1\",
        \"connectionConfiguration\": {\"bucketName\": \"$BUCKET\", \"bucketOwnerAccountId\": \"$ACCOUNT_ID\"},
        \"filterConfiguration\": {\"inclusionPrefixes\": [\"policies/\"]}
      }
    }
  }" --query dataSource.dataSourceId --output text)
echo "data source: $DS_ID"
wait_for "aws bedrock-agent get-data-source --knowledge-base-id $KB_ID --data-source-id $DS_ID --query dataSource.status --output text" AVAILABLE

# 3. Ingestion role for the AWS Context connection, scoped to this knowledge base.
export KB_ID
aws iam create-role --role-name wsctx-kb-ingestion-role \
  --assume-role-policy-document "$(render kb-ingestion-trust.json)" --query Role.Arn --output text
aws iam put-role-policy --role-name wsctx-kb-ingestion-role --policy-name ingest \
  --policy-document "$(render kb-ingestion-policy.json)"
sleep 10

# 4. The connection (caller credentials for queries, so no accessConfig).
KB_CONN=$(aws context create-connection --cli-input-json "{
  \"name\": \"wsctx-policy-docs\",
  \"dataSource\": {\"type\": \"BEDROCK_KNOWLEDGE_BASE\",
                   \"location\": {\"arn\": \"arn:aws:bedrock:$AWS_REGION:$ACCOUNT_ID:knowledge-base/$KB_ID\"}},
  \"ingestionConfig\": {\"roleArn\": \"arn:aws:iam::$ACCOUNT_ID:role/wsctx-kb-ingestion-role\"}
}" --query id --output text)
echo "connection: $KB_CONN"
wait_for "aws context get-connection --connection-id $KB_CONN --query status --output text" ACTIVE

# 5. Add the mapping. UpdateAgentContext replaces the list, so send the Glue mapping too.
MAPPINGS=$(aws context get-agent-context --agent-context-id "$AC" \
  --query 'connectionMappings[].{connectionId:connectionId,ontologyMappings:ontologyMappings}' --output json)
MAPPINGS=$(echo "$MAPPINGS" | python3 -c "
import json,sys; m=json.load(sys.stdin)
m.append({'connectionId':'$KB_CONN','ontologyMappings':[{'ontologyId':'arn:aws:context:$AWS_REGION::ontology/business-process'}]})
print(json.dumps(m))")
aws context update-agent-context --agent-context-id "$AC" --connection-mappings "$MAPPINGS" --query status --output text
wait_for "aws context get-agent-context --agent-context-id $AC --query status --output text" ACTIVE

# 6. Sync the data source. This is what sends the document to AWS Context.
JOB=$(aws bedrock-agent start-ingestion-job --knowledge-base-id "$KB_ID" --data-source-id "$DS_ID" \
  --query ingestionJob.ingestionJobId --output text)
wait_for "aws bedrock-agent get-ingestion-job --knowledge-base-id $KB_ID --data-source-id $DS_ID --ingestion-job-id $JOB --query ingestionJob.status --output text" COMPLETE
aws bedrock-agent get-ingestion-job --knowledge-base-id "$KB_ID" --data-source-id "$DS_ID" \
  --ingestion-job-id "$JOB" --query ingestionJob.statistics
echo "KB_ID=$KB_ID DS_ID=$DS_ID KB_CONN=$KB_CONN"
