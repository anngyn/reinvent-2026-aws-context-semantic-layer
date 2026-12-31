# reinvent-2026-aws-context-semantic-layer

A hands-on workshop on **AWS Context**, and AWS Context in AWS Quick, from re:Invent 2026. It gives an agent the business rule behind a number, then tests whether the agent uses it.

**Workshop site:** https://anngyn.github.io/reinvent-2026-aws-context-semantic-layer/

Part of a series on re:Invent 2026 launches. The first one, a governed fraud-investigation agent built on Athena DuckDB, IAM agent identity, Aurora branching, and AWS Greenlight, is in [reinvent-2026-governed-fraud-agent](https://github.com/anngyn/reinvent-2026-governed-fraud-agent).

## The problem

An agent can find the right table and still give a confidently wrong answer, because the business rule lives in documents and people's heads. The recap's example: three loans, $1,000,000 at 2% default risk and two of $10,000 at 40%. A simple average says 27.3%; the bank weights by loan size, which gives 2.75%.

## What happened when I ran it

Run on 31 December 2026 in us-east-1 with Claude Haiku 4.5 on Amazon Bedrock. Question: "What is the average default risk of our loan portfolio?"

| Consumer | Before the correction | After |
|---|---|---|
| Strands agent with the Glue schema and Athena only | 27.3% (3 of 3 runs) | not re-run |
| Strands agent with AWS Context MCP tools | 27.3% (3 of 3 runs) | 2.75% (3 of 3 runs) |
| AWS Context `AgenticRetrieve` | 2.75%, citing the policy | 2.75%, citing the metric and the policy |

- Connecting the policy document was not enough for the agent: search returned a `default risk` metric node with no definition, and the document node without its text.
- One expert correction, the definition written onto the metric node, fixed every run. It published at once until a curation policy held direct edits for review.
- A role with only AWS Context permissions couldn't read the data, but could still read table and column names. The policy disappeared for it.
- Bedrock cost for the nine agent runs: 300,913 input and 4,381 output tokens, $0.32 at list price.

The AWS Quick part is documented but not run: the lab account has no Quick subscription. See [BLOCKERS.md](BLOCKERS.md).

## Requirements

- An AWS account in us-east-1, us-west-2 or eu-west-1 (the Regions with AWS Context), and an admin identity for setup.
- AWS CLI 2.44.8 or later and boto3 1.45.8 or later (both have `context`).
- Python 3 with `strands-agents` and `mcp-proxy-for-aws`. I used Python 3.13, strands-agents 1.71.0, mcp-proxy-for-aws 2.0.3 and boto3 1.45.11.
- Access to `us.anthropic.claude-haiku-4-5-20251001-v1:0` on Bedrock.

## How to run

All files are in [`code/`](code/). Run from that folder with `AWS_REGION=us-east-1`, in this order:

| Step | Command | Workshop part |
|---|---|---|
| Data | `./01_setup_data.sh` (plus an Athena workgroup `wsctx-wg` with a result location) | 3 |
| Glue connection | `./02_glue_connection.sh` | 4 |
| Agent Context | `GLUE_CONN=conn-... ./03_create_agent_context.sh` | 5 |
| Policy knowledge base | `AC=ac-... ./04_policy_knowledge_base.sh` | 6 |
| Ask | `python agent.py table "<question>" <label>` and `AGENT_CONTEXT_ID=ac-... python agent.py context "<question>" <label>` | 7 |
| Correct | `AGENT_CONTEXT_ID=ac-... python correct_metric.py` | 8 |
| Identity check | `AGENT_CONTEXT_ID=ac-... GLUE_CONN=conn-... python identity_check.py` | 9 |
| Review gate | `AGENT_CONTEXT_ID=ac-... python review_gate.py` | 10 |
| Clean up | `AC=... GLUE_CONN=... KB_CONN=... KB_ID=... ./cleanup.sh` | 13 |

The saved output of every run is in [`code/outputs/`](code/outputs/). [`code/diagram.py`](code/diagram.py) draws the architecture image.

## Notes

- Account IDs are replaced with `<ACCOUNT_ID>` in everything committed. Resource IDs in the outputs belong to resources that were deleted at the end of the run.
- Everything created was deleted with `cleanup.sh`; its output is on the Clean up page.
