#!/usr/bin/env bash
# Deletes everything this workshop created, in dependency order, and checks each deletion.
# Usage: AC=ac-... GLUE_CONN=conn-... KB_CONN=conn-... KB_ID=... ./cleanup.sh
set -uo pipefail
export AWS_REGION=${AWS_REGION:-us-east-1}
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
BUCKET=wsctx-data-$ACCOUNT_ID-$AWS_REGION
gone() { if eval "$1" >/dev/null 2>&1; then echo "STILL THERE: $2"; else echo "deleted: $2"; fi; }

# Curation policy: detach from the Agent Context, then delete.
for pol in $(aws context list-curation-policies --query "items[?name=='wsctx-review-direct-edits'].id" --output text); do
  aws context disassociate-curation-policy --agent-context-id "$AC" --curation-policy-id "$pol"
  aws context delete-curation-policy --curation-policy-id "$pol"
done

# Agent Context first: a connection that is still mapped can't be deleted.
aws context delete-agent-context --agent-context-id "$AC" >/dev/null
while aws context get-agent-context --agent-context-id "$AC" --query status --output text 2>/dev/null; do sleep 10; done
gone "aws context get-agent-context --agent-context-id $AC" "agent context $AC"

for c in "$KB_CONN" "$GLUE_CONN"; do
  aws context delete-connection --connection-id "$c" >/dev/null
  while aws context get-connection --connection-id "$c" --query status --output text 2>/dev/null; do sleep 5; done
  gone "aws context get-connection --connection-id $c" "connection $c"
done

# Knowledge base and its data source.
for ds in $(aws bedrock-agent list-data-sources --knowledge-base-id "$KB_ID" --query 'dataSourceSummaries[].dataSourceId' --output text); do
  aws bedrock-agent delete-data-source --knowledge-base-id "$KB_ID" --data-source-id "$ds" >/dev/null
done
while [ -n "$(aws bedrock-agent list-data-sources --knowledge-base-id "$KB_ID" --query 'dataSourceSummaries[].dataSourceId' --output text 2>/dev/null)" ]; do sleep 10; done
aws bedrock-agent delete-knowledge-base --knowledge-base-id "$KB_ID" >/dev/null
while aws bedrock-agent get-knowledge-base --knowledge-base-id "$KB_ID" --query knowledgeBase.status --output text 2>/dev/null; do sleep 10; done
gone "aws bedrock-agent get-knowledge-base --knowledge-base-id $KB_ID" "knowledge base $KB_ID"

# IAM roles (inline policies first).
for r in wsctx-glue-ingestion-role wsctx-kb-service-role wsctx-kb-ingestion-role wsctx-analyst-context-only; do
  for p in $(aws iam list-role-policies --role-name "$r" --query PolicyNames --output text 2>/dev/null); do
    aws iam delete-role-policy --role-name "$r" --policy-name "$p"
  done
  aws iam delete-role --role-name "$r" 2>/dev/null
  gone "aws iam get-role --role-name $r" "iam role $r"
done

# Athena, Glue, S3.
aws athena delete-work-group --work-group wsctx-wg --recursive-delete-option
gone "aws athena get-work-group --work-group wsctx-wg" "athena workgroup wsctx-wg"
aws glue delete-table --database-name wsctx_lending --name loans
aws glue delete-database --name wsctx_lending
gone "aws glue get-database --name wsctx_lending" "glue database wsctx_lending"
aws s3 rm "s3://$BUCKET" --recursive --quiet
aws s3api delete-bucket --bucket "$BUCKET"
gone "aws s3api head-bucket --bucket $BUCKET" "s3 bucket wsctx-data-<account>-$AWS_REGION"

# Put Glue auto-discovery back the way it was before the workshop.
aws glue put-catalog-discovery --mode OPTED_OUT >/dev/null
until [ "$(aws glue get-catalog-discovery --query Mode --output text)" = "OPTED_OUT" ]; do sleep 5; done
echo "glue catalog discovery: $(aws glue get-catalog-discovery --query Mode --output text)"
