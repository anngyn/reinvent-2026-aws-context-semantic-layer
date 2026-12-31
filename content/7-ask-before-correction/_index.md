---
title: "Ask the question three ways"
weight: 7
chapter: false
pre: "<b>7. </b>"
---

The question is the one a portfolio manager would type: **"What is the average default risk of our loan portfolio?"** It goes to three consumers, each three times except the single `AgenticRetrieve` call:

1. A Strands agent with the Glue schema and Athena, and no AWS Context.
2. The same agent with AWS Context tools over MCP.
3. AWS Context `AgenticRetrieve`, called directly.

Both agents use Claude Haiku 4.5 at temperature 0 and the same system prompt: *"You are a data analyst at a commercial bank. Answer questions about the bank's loan book with your tools. Look at the data before you answer, and give a number."*

## The agent and its two modes

[`agent.py`](https://github.com/anngyn/reinvent-2026-aws-context-semantic-layer/blob/main/code/agent.py) saves each run to `outputs/<label>.json` with the answer, every tool call, the token counts and the time.

```bash
Q="What is the average default risk of our loan portfolio?"
python agent.py table "$Q" 1-table-only
AGENT_CONTEXT_ID=$AC python agent.py context "$Q" 2-context
```

In `table` mode the agent has two tools: `describe_table`, which returns the Glue table and column comments, and `run_sql`, which runs one `SELECT` on Athena and polls it until it finishes.

In `context` mode it gets AWS Context tools from the MCP endpoint `https://context-mcp.us-east-1.api.aws/mcp`, signed with SigV4 for the service name `context-mcp`:

```python
factory = lambda: aws_iam_streamablehttp_client(endpoint=MCP_ENDPOINT, aws_region=REGION,
                                                aws_service="context-mcp")
with MCPClient(factory) as mcp:
    agent = Agent(model=model, tools=context_tools(mcp), system_prompt=prompt)
```

### Two things about the MCP server

**`tools/list` has a second page.** The server (`ContextMcpGateway` 1.0.0, protocol `2025-11-25`, initialized in 0.82 s) returned 18 tools in two pages: 4, then 14. Strands' `list_tools_sync()` returns only the first page and sets `pagination_token`, so an agent built the obvious way sees 4 tools. `context_tools()` loops until the token is empty:

```python
def context_tools(client: MCPClient):
    tools, token = [], None
    while True:
        page = client.list_tools_sync(pagination_token=token)
        tools += [t for t in page if t.tool_name in READ_ONLY_TOOLS]
        token = page.pagination_token
        if not token:
            return tools
```

**Keep only the read-only tools.** The 18 include write tools such as `CreateChangeSet`, `AcceptCurationProposal` and `PutTrace`. An analyst agent has no business approving changes to the context it reads, so `agent.py` keeps five: `context___SearchAgentContext`, `context___TraverseAgentContext`, `context___AgenticRetrieve`, `context___ExecuteSql` and `context___GetAgentContext`.

Even those five are heavy. The definition of `SearchAgentContext` alone is 21,652 characters, and the five together are 58,487. Each model call of the context agent used about 15,000 input tokens, against about 900 for the table-only agent.

## Run 1: the table-only agent

All three runs made the same two tool calls and gave the same answer, word for word:

```sql
SELECT AVG(default_risk) as average_default_risk FROM wsctx_lending.loans
-- 0.2733333333333334
```

> The **average default risk of your loan portfolio is approximately 0.273 or 27.3%**. This means that, on average across all loans in the portfolio, there is a 27.3% probability that a loan will default within the next 12 months. This is a relatively high default risk level that may warrant attention to portfolio management and risk mitigation strategies.

It's wrong, and it comes with advice. Each run took 3 model calls and 2,657 input and 253 output tokens, in 13.2, 15.0 and 21.4 seconds.

## Run 2: the agent with AWS Context tools

All three runs searched once, ran SQL once, and answered 27.3%. They never called `AgenticRetrieve`, although it was in the toolset. The top three results of the search for `default risk loan portfolio` were:

| Score | Node | What it carried |
|---|---|---|
| 1.30 | METRIC `default risk` | a name and an ID, no description |
| 0.74 | COLUMN `default_risk` | type and the column comment |
| 0.48 | DOCUMENT `credit-risk-reporting-policy.md` | title, S3 URI, content hash, timestamps, **no text** |

The best match was the right concept with nothing in it. The agent then ran, through `ExecuteSql` on the Glue connection:

```sql
SELECT AVG("default_risk") as average_default_risk
FROM "arn:aws:glue:us-east-1:<ACCOUNT_ID>:table/wsctx_lending/loans"
```

> Based on the analysis of your loan portfolio, **the average default risk is 0.273 or approximately 27.3%**. ... This metric is calculated from the `default_risk` column in your loans table, which represents the probability of default for each individual loan.

Each run took 3 model calls, about 44,900 input tokens and 523 to 538 output tokens, in 16.9 to 17.4 seconds.

## Run 3: AgenticRetrieve

`AgenticRetrieve` takes the question and answers it on the AWS Context side. I called it from Python and saved the response to [`outputs/3-agentic-retrieve.json`](https://github.com/anngyn/reinvent-2026-aws-context-semantic-layer/blob/main/code/outputs/3-agentic-retrieve.json). That call is not saved as a script in the repo; it is the same `agentic_retrieve` call that [`identity_check.py`](https://github.com/anngyn/reinvent-2026-aws-context-semantic-layer/blob/main/code/identity_check.py) makes:

```python
ctx = boto3.client("context", region_name="us-east-1")
r = ctx.agentic_retrieve(agentContextId=AC, messages=[{"role": "USER", "content": QUESTION}])
r["answer"], r["citations"], r["retrievedContext"]
```

It answered in 11.0 seconds:

> The average default risk of the loan portfolio is **about 2.75%** (0.02745). This is the exposure-weighted figure. It covers 3 loans with $1,020,000 in total principal.
>
> Credit Risk Reporting Policy CRP-7 defines portfolio default risk as `sum(principal_usd * default_risk) / sum(principal_usd)`. It says that "average risk" or "average default risk" means this weighted figure. ...
>
> A simple unweighted average of `default_risk` would give 27.3%. I'm showing it only for contrast. The policy says never to report it, because it overstates the risk of a book that is mostly large, safe loans.

The difference is in what it retrieved. Its `retrievedContext` held 12 entities, and the first was the policy document **with its full text**. The others were the table, its four columns, the database, the empty metric node, the document node, the two lineage nodes, and the result of a SQL query it ran itself, which computed both figures:

```sql
SELECT SUM(CAST("principal_usd" AS DOUBLE) * "default_risk") / SUM(CAST("principal_usd" AS DOUBLE)) AS "weighted_default_risk",
       AVG("default_risk") AS "simple_avg", COUNT(*) AS "loan_count", SUM("principal_usd") AS "total_principal"
FROM "arn:aws:glue:us-east-1:<ACCOUNT_ID>:table/wsctx_lending/loans"
-- 0.027450980392156862   0.2733333333333334   3   1020000.0
```

The citations point each part of the answer at its source: the table for the number, the policy document for the definition, the `principal_usd` and `default_risk` columns for the inputs, and the document plus the table for the closing paragraph.

## Results before the correction

| Consumer | Answer | Time | Input tokens per run |
|---|---|---|---|
| Table-only agent, 3 runs | 27.3% every time | 13.2 to 21.4 s | 2,657 |
| Agent with AWS Context tools, 3 runs | 27.3% every time | 16.9 to 17.4 s | about 44,900 |
| `AgenticRetrieve`, 1 call | 2.75% with citations | 11.0 s | not reported |

Search gave my agent the document's metadata. `AgenticRetrieve` gave itself the document's text. Nothing my agent received said "weighted".

**My take.** Connecting the policy was not enough for an agent I built myself. Search returns nodes, and the node that mattered was empty, so the definition has to live on the node before a search-and-SQL agent can use it. `AgenticRetrieve` got it right and cited its sources, but my agent never picked it even with it in the toolset, so I wouldn't count on a model choosing it. The token bill surprised me too: about 17 times the input tokens of the table-only agent for the same question, before the answer even improved.
