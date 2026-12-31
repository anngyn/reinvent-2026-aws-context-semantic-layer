#!/usr/bin/env bash
# Creates the S3 bucket, uploads the loan table and the policy document,
# and registers the table in the Glue Data Catalog. Region: us-east-1.
set -euo pipefail
export AWS_REGION=${AWS_REGION:-us-east-1}
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
BUCKET=wsctx-data-$ACCOUNT_ID-$AWS_REGION
DB=wsctx_lending
HERE=$(cd "$(dirname "$0")" && pwd)

aws s3api create-bucket --bucket "$BUCKET" >/dev/null
aws s3api put-public-access-block --bucket "$BUCKET" --public-access-block-configuration \
  BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
aws s3 cp "$HERE/data/loans.csv" "s3://$BUCKET/tables/loans/loans.csv"
aws s3 cp "$HERE/data/credit-risk-reporting-policy.md" "s3://$BUCKET/policies/credit-risk-reporting-policy.md"

aws glue create-database --database-input "{\"Name\":\"$DB\",\"Description\":\"Commercial lending data\"}"
aws glue create-table --database-name "$DB" --table-input "{
  \"Name\": \"loans\",
  \"Description\": \"Commercial loan book, one row per loan\",
  \"TableType\": \"EXTERNAL_TABLE\",
  \"Parameters\": {\"classification\": \"csv\", \"skip.header.line.count\": \"1\"},
  \"StorageDescriptor\": {
    \"Columns\": [
      {\"Name\": \"loan_id\",       \"Type\": \"string\", \"Comment\": \"Loan identifier\"},
      {\"Name\": \"borrower\",      \"Type\": \"string\", \"Comment\": \"Borrower name\"},
      {\"Name\": \"principal_usd\", \"Type\": \"bigint\", \"Comment\": \"Loan principal in US dollars\"},
      {\"Name\": \"default_risk\",  \"Type\": \"double\", \"Comment\": \"Probability that the loan defaults in the next 12 months, from 0 to 1\"}
    ],
    \"Location\": \"s3://$BUCKET/tables/loans/\",
    \"InputFormat\": \"org.apache.hadoop.mapred.TextInputFormat\",
    \"OutputFormat\": \"org.apache.hadoop.hive.ql.io.HiveIgnoreKeyTextOutputFormat\",
    \"SerdeInfo\": {\"SerializationLibrary\": \"org.apache.hadoop.hive.serde2.lazy.LazySimpleSerDe\",
                   \"Parameters\": {\"field.delim\": \",\"}}
  }
}"
echo "bucket=$BUCKET database=$DB table=loans"
