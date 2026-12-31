---
title: "Prerequisites"
weight: 2
chapter: false
pre: "<b>2. </b>"
---

## Region: us-east-1

AWS Context is available in three Regions: US East (N. Virginia), US West (Oregon) and Europe (Ireland), per the [supported Regions page](https://docs.aws.amazon.com/context/latest/userguide/what-is-supported-regions.html). My lab account's default Region, us-east-2, is not one of them, so everything in this workshop runs in **us-east-1**. AWS Quick can attach an Agent Context in the same three Regions.

## Tools

- **AWS CLI 2.44.8 or later.** 2.44.8 has `aws context` with 51 commands.
- **boto3 1.45.8 or later.** 1.45.8 has the `context` client (protocol `smithy-rpc-v2-cbor`, API version `2022-07-26`).
- **Python 3 with Strands Agents and the MCP proxy for AWS.** I ran the agent with Python 3.13, `strands-agents` 1.71.0, `mcp-proxy-for-aws` 2.0.3 and boto3 1.45.11. The proxy signs MCP requests with SigV4.
- **Access to Claude Haiku 4.5 on Bedrock in us-east-1**, through the inference profile `us.anthropic.claude-haiku-4-5-20251001-v1:0`. My first call answered in 6.25 seconds. My account allows 10 requests a minute, so [`agent.py`](https://github.com/anngyn/reinvent-2026-aws-context-semantic-layer/blob/main/code/agent.py) uses botocore's adaptive retry mode with 10 attempts. Set `MODEL_ID` to use another model.
- **An admin identity for setup.** The scripts create IAM roles, a Glue database, a Bedrock knowledge base and AWS Context resources. Part 9 also creates a role that only this identity can assume.

```bash
git clone https://github.com/anngyn/reinvent-2026-aws-context-semantic-layer.git
cd reinvent-2026-aws-context-semantic-layer/code
python3 -m venv .venv
.venv/bin/pip install "boto3>=1.45.8" strands-agents mcp-proxy-for-aws
export AWS_REGION=us-east-1
aws --version
```

## Check Glue catalog discovery first

Part 4 turns on Glue catalog discovery, which is what makes Glue send metadata to AWS Context. Note the current value so you can put it back afterwards. In my account it was off:

```bash
aws glue get-catalog-discovery --query Mode --output text
# OPTED_OUT
```

[`cleanup.sh`](https://github.com/anngyn/reinvent-2026-aws-context-semantic-layer/blob/main/code/cleanup.sh) sets it back to `OPTED_OUT`. If yours was already `OPTED_IN`, remove that last step from the script.

## Resource names

Every resource starts with `wsctx`. The bucket name includes your account ID and Region: `wsctx-data-<account>-us-east-1`. The scripts read the account ID with `aws sts get-caller-identity`.

The Python scripts replace 12-digit numbers with `<ACCOUNT_ID>` before they save an output, using the regex `\b\d{12}\b`. That missed the account ID inside URL-encoded node IDs such as `glueTable:arn%3Aaws%3Aglue%3Aus-east-1%3A<id>%3Atable...`, because `A` and the first digit are both word characters, so there is no word boundary between them. I found them in 8 of the 14 saved outputs and replaced them by hand. Check your own outputs before you share them.
