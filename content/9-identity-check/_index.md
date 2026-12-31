---
title: "Ask as a role without data access"
weight: 9
chapter: false
pre: "<b>9. </b>"
---

Both connections were created without a data access role, so AWS Context should read the table with the caller's own credentials. This part checks that, and what else changes for a caller with fewer permissions.

## The role

[`identity_check.py`](https://github.com/anngyn/reinvent-2026-aws-context-semantic-layer/blob/main/code/identity_check.py) creates `wsctx-analyst-context-only`, which only the admin identity can assume. Its one inline policy allows the AWS Context retrieval actions on this one Agent Context, and nothing on Glue, S3, Lake Formation or Bedrock:

```json
{ "Effect": "Allow",
  "Resource": "arn:aws:context:us-east-1:<ACCOUNT_ID>:agent-context/<id>",
  "Action": ["context:SearchAgentContext", "context:TraverseAgentContext",
             "context:AgenticRetrieve", "context:AgenticRetrieveStream", "context:ExecuteSql"] }
```

The script then asks three things as the admin user and as the role: the weighted SQL through `ExecuteSql`, a search for `default risk`, and the question through `AgenticRetrieve`.

```bash
AGENT_CONTEXT_ID=$AC GLUE_CONN=$GLUE_CONN python identity_check.py
```

## What came back

From [`outputs/7-identity-check.json`](https://github.com/anngyn/reinvent-2026-aws-context-semantic-layer/blob/main/code/outputs/7-identity-check.json):

| Call | Admin user | `wsctx-analyst-context-only` |
|---|---|---|
| `ExecuteSql`, weighted formula | `0.027450980392156862` | `AccessDeniedException` (below) |
| Search `default risk`, top 5 names | `default risk`, `default_risk`, `credit-risk-reporting-policy.md`, `principal_usd`, `borrower` | `default_risk`, `principal_usd`, `borrower`, `loans`, `loan_id` |
| `AgenticRetrieve` | about 2.75%, cites CRP-7 | no number, asks which formula |

The SQL error says exactly why:

```
AccessDeniedException: The query engine denied access for this query. The connection has no
DataAccessRole, so the tables are read with the caller's credentials: check that the caller
can read the listed tables.
```

`AgenticRetrieve` hit the same wall and said so. Its answer for the role, shortened:

> I couldn't calculate the average default risk. The query on the loans table failed because access was denied. The error said the analyst role isn't authorized to run `glue:GetTable` on that table, so I have no figures to report.
>
> "Average" could mean two things, and I would run both once access is granted:
> - **Simple average:** `AVG(default_risk)` across all loans.
> - **Principal-weighted average:** `SUM(default_risk * principal_usd) / SUM(principal_usd)`. This is usually the better measure of portfolio risk, because larger loans count for more.

## What this shows

**The data is protected by the caller's own permissions.** Without Glue and S3 access, no SQL ran, and nothing in either answer came from the table's rows. The error message tells the caller what to check.

**The schema is not.** The role has no `glue:GetTable`, yet search returned the table and its column names, and `AgenticRetrieve` listed all four columns and what each one holds. Anyone allowed to search the Agent Context can read the catalog metadata it holds.

**The business rule disappeared for this role.** Its search results had no `default risk` metric and no policy document, and `AgenticRetrieve` never mentioned the policy: it offered both formulas and asked which one I wanted. Both missing nodes came from the knowledge base connection. My guess is that the role needs read access to the knowledge base, `bedrock:Retrieve` for example, to see entities that came from it. I didn't test that.

**My take.** The data permissions held, and the error messages are clear enough to act on. Two results I wouldn't have guessed: the schema is visible without any Glue permission, and the policy vanished together with the knowledge base permissions, while the table metadata stayed. The next test I'd run is a role that can read the table but not the knowledge base. If it gets 27.3% back, the rule doesn't travel with the data, and every role that can query the loans also needs read access to the policy.
