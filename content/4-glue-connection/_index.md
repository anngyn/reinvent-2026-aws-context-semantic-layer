---
title: "Connect the Glue Data Catalog"
weight: 4
chapter: false
pre: "<b>4. </b>"
---

AWS Glue sends the catalog metadata to AWS Context, through an ingestion role you create, and only while catalog discovery is on. [`02_glue_connection.sh`](https://github.com/anngyn/reinvent-2026-aws-context-semantic-layer/blob/main/code/02_glue_connection.sh) does three things.

## 1. Turn on catalog discovery

```bash
aws glue put-catalog-discovery --mode OPTED_IN
aws glue get-catalog-discovery --query Mode --output text
# OPTED_IN
```

It was `OPTED_OUT` in my account, and the change took effect immediately.

## 2. The ingestion role

The role is assumed by `glue.amazonaws.com`, and the trust policy limits that to your account's catalog ([`iam/glue-ingestion-trust.json`](https://github.com/anngyn/reinvent-2026-aws-context-semantic-layer/blob/main/code/iam/glue-ingestion-trust.json)). It may send metadata and ingest it into AWS Context, and nothing else ([`iam/glue-ingestion-policy.json`](https://github.com/anngyn/reinvent-2026-aws-context-semantic-layer/blob/main/code/iam/glue-ingestion-policy.json)):

```json
{ "Sid": "IngestFromGlueDataCatalog", "Effect": "Allow",
  "Action": "context:IngestAgentContext", "Resource": "*",
  "Condition": {
    "ArnLike": { "context:SourceArn": [
      "arn:aws:glue:REGION:ACCOUNT_ID:catalog",
      "arn:aws:glue:REGION:ACCOUNT_ID:catalog/*",
      "arn:aws:glue:REGION:ACCOUNT_ID:connection/*" ] },
    "StringEquals": { "aws:ResourceAccount": "${aws:PrincipalAccount}" } } },
{ "Sid": "SendGlueMetadata", "Effect": "Allow",
  "Action": "glue:SendMetadata",
  "Resource": "arn:aws:glue:REGION:ACCOUNT_ID:catalog" }
```

The script fills in `REGION` and `ACCOUNT_ID` with `sed`, then sleeps 10 seconds so the new role exists everywhere before AWS Context checks that it may pass it.

## 3. The connection

```bash
aws context create-connection --cli-input-json '{
  "name": "wsctx-glue-lending",
  "dataSource": {"type": "GLUE_DATA_CATALOG",
                 "location": {"arn": "arn:aws:glue:us-east-1:<account>:catalog"}},
  "scope": {"selectors": [{"path": [{"level": "glueService", "id": "GLUE"}]}]},
  "ingestionConfig": {"roleArn": "arn:aws:iam::<account>:role/wsctx-glue-ingestion-role"}
}'
```

The connection was `ACTIVE` 40 seconds after I started the script, including the 10-second sleep. Keep its ID:

```bash
export GLUE_CONN=conn-...
```

## The choice that matters later: no data access role

The request has no `accessConfig`, so the connection has no data access role. When an agent runs SQL through this connection, AWS Context reads the table **with the caller's own credentials**. An analyst whose role can't read the table gets nothing back. Part 9 tests exactly that, and part 11 shows what it means for AWS Quick, where every user calls through one shared role.

**My take.** The ingestion role is boilerplate. The line that isn't in the request is the real decision: with caller credentials, each user's own IAM permissions decide what the agent can read, which is what I want for analysts and agents that run under their own roles. For a shared front end it's the opposite, because the front end's role becomes everyone's role. I'd decide this per connection before anyone builds on it, since changing it later changes who sees what.
