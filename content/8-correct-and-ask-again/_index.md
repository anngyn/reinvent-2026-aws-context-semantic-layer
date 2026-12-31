---
title: "Correct the metric and ask again"
weight: 8
chapter: false
pre: "<b>8. </b>"
---

A credit risk expert would fix this the obvious way: write the definition onto the `default risk` metric and link the metric to the two columns it uses. In AWS Context that is a changeset.

## The correction

[`correct_metric.py`](https://github.com/anngyn/reinvent-2026-aws-context-semantic-layer/blob/main/code/correct_metric.py) finds the metric node and the two column nodes by search, then sends one changeset with three operations:

```python
definition = (
    "Portfolio default risk (policy CRP-7). Exposure-weighted average of default_risk, weighted "
    "by loan size: SUM(principal_usd * default_risk) / SUM(principal_usd) over "
    "wsctx_lending.loans. 'Average default risk' of the portfolio always means this figure. "
    "Never report AVG(default_risk): it gives a $10,000 loan the same weight as a $1,000,000 loan."
)
ops = [
    {"update": {"entity": {"nodeId": metric}, "properties": {
        "nodeType": s("AWS::CONTEXT::METRIC"),   # required even on an update
        "metricId": s(metric.split(":", 1)[1]),  # the key the node ID is built from
        "description": s(definition)}}},
    {"put": {"entity": {"edgeId": {"from": metric, "to": principal}},
             "properties": {"edgeType": s("AWS::CONTEXT::MAPS_TO")}}},
    {"put": {"entity": {"edgeId": {"from": metric, "to": risk}},
             "properties": {"edgeType": s("AWS::CONTEXT::MAPS_TO")}}},
]
ctx.create_change_set(agentContextId=AC, operations=ops)
```

```bash
AGENT_CONTEXT_ID=$AC python correct_metric.py
```

It took three rejected attempts to get there. Each error named what was wrong:

| What the request had | Error |
|---|---|
| an update without `nodeType` | `operation missing nodeType` |
| `nodeType`, but no `metricId` | `Cannot construct nodeId for nodeType AWS::CONTEXT::METRIC: field 'metricId' is absent` |
| `expression` and `source` on the metric | `The change edits expression, source on an existing source entity. A curator may change only description or curationStatus on a source entity...` |

The last one is a rule worth knowing: on a node that came from a source, here the extraction from the policy document, a curator can change only `description` and `curationStatus`. The definition has to go in the description.

The accepted changeset came back like this ([`outputs/4-correction.json`](https://github.com/anngyn/reinvent-2026-aws-context-semantic-layer/blob/main/code/outputs/4-correction.json)):

```json
{ "metric": "metric:ea0cf19a150d7b6f", "status": "PUBLISHED",
  "accessControl": "NO_ACL", "id": "cs-d7d8b866f495de32b56a48afd2978379" }
```

`PUBLISHED`, at once. The default curation policy holds only `TRACE_ANALYSIS` and `ONTOLOGY_GROUNDING` changesets, so a direct edit like this one goes live with no review. Part 10 changes that.

## Run 5: the agent with AWS Context tools, again

Same question, same agent, three runs. All three answered 2.75%:

| Run | Answer | Model calls | Input / output tokens | Time |
|---|---|---|---|---|
| a | "**the average default risk is 0.0275 or 2.75%**" | 3 | 45,147 / 622 | 14.2 s |
| b | "**approximately 2.75%** (or more precisely, 0.0275 or 2.745%)" | 3 | 45,184 / 627 | 17.7 s |
| c | "**0.0275 or 2.75%**" | 4 | 67,845 / 789 | 21.3 s |

The search was the same as in run 2, and the metric node now ranked at 1.35 and carried the description. The SQL changed with it:

```sql
SELECT SUM("principal_usd" * "default_risk") / SUM("principal_usd") AS avg_default_risk
FROM "arn:aws:glue:us-east-1:<ACCOUNT_ID>:table/wsctx_lending/loans"
-- 0.027450980392156862
```

Run c also traversed the graph from the metric node (`OUTGOING`, depth 2) before running SQL, and found the edges the correction and the extraction had made: `RELATED_TO` the policy document, and `MAPS_TO` both `default_risk` and `principal_usd`. That extra call is why it used 4 model calls and about 50% more tokens.

Run b's answer names the policy: "This approach aligns with your bank's credit risk reporting policy (CRP-7)". The policy ID is in my description; the document node the agent saw carried no text.

## Run 6: AgenticRetrieve, again

`AgenticRetrieve` answered 2.75% in 9.4 seconds ([`outputs/6-agentic-retrieve-after-correction.json`](https://github.com/anngyn/reinvent-2026-aws-context-semantic-layer/blob/main/code/outputs/6-agentic-retrieve-after-correction.json)):

> The average default risk of your loan portfolio is **about 2.75%** (0.02745). It is the exposure-weighted figure, calculated over 3 loans with total principal of $1,020,000.
>
> Policy CRP-7 defines "average default risk" as the exposure-weighted average ... over `wsctx_lending.loans`. I used that definition, not a simple `AVG(default_risk)`. The policy says a simple average gives a small loan the same weight as a large one.

Two things changed from run 3. Its citations now name the metric node `metric:ea0cf19a150d7b6f` next to the policy document for the definition, with the table for the number. And its SQL computed only the weighted figure; in run 3 it computed the simple average as well, to show for contrast.

## Tracing the answer back

The workshop's plan asked whether the answer traces back to its source. It does, in three hops: the `AgenticRetrieve` citation names the metric node, the metric's description names policy CRP-7, and the metric's `RELATED_TO` edge leads to the document node, whose properties hold the S3 URI of `credit-risk-reporting-policy.md`.

| Consumer | Before the correction | After |
|---|---|---|
| Table-only agent | 27.3% (3 of 3) | not re-run: it can't see AWS Context |
| Agent with AWS Context tools | 27.3% (3 of 3) | 2.75% (3 of 3) |
| `AgenticRetrieve` | 2.75% | 2.75%, now citing the metric node |

**My take.** One description on one node fixed every run, and the agent's SQL now matches the policy. The error messages were good; each named the missing field. Two things bother me. The fix went live the moment I sent it, with nobody checking it. And the link between the answer and CRP-7 is only as good as the text I typed: if I had written the wrong formula, the agent would have used it just as faithfully. I'd turn on the review gate in part 10 before anyone is allowed to write corrections.
