---
title: "Introduction"
weight: 1
chapter: false
pre: "<b>1. </b>"
---

## The problem

A bank has three commercial loans:

| Loan | Borrower | Principal | Default risk |
|---|---|---|---|
| L-001 | Northwind Logistics | $1,000,000 | 2% |
| L-002 | Contoso Bakery | $10,000 | 40% |
| L-003 | Fabrikam Florist | $10,000 | 40% |

Ask for the average default risk and a simple average gives (0.02 + 0.40 + 0.40) / 3 = **27.3%**. The bank's credit risk policy weights each loan by its size: (1,000,000 × 0.02 + 10,000 × 0.40 + 10,000 × 0.40) / 1,020,000 = **2.75%**. Almost all of the money sits in the safe loan, so the simple average reports about ten times the risk the bank actually carries.

Nothing in the table says which formula is right. The rule is in a policy document, CRP-7, owned by the Chief Risk Officer. An agent that reads only the schema will pick the simple average, and it did, three times out of three.

## What AWS Context does

AWS Context builds a graph for agents, called an **Agent Context**, from connections to your data. In this workshop there are two connections:

- An **AWS Glue Data Catalog** connection brings in the database, the table, its columns and their comments, and lineage.
- An **Amazon Bedrock knowledge base** connection brings in the policy document. AWS Context extracts entities from it, such as a metric called "default risk".

Agents read the graph over MCP or the API: search it, traverse it, run SQL through it, or call `AgenticRetrieve`, which gathers context and answers the question in one call. When the graph is wrong, an expert writes a correction as a **changeset**, and **curation policies** decide whether a changeset publishes at once or waits for review. AWS Quick can attach an Agent Context as a knowledge source for its chat.

## Architecture

![What this workshop built in us-east-1](/images/1/architecture.png)

The hands-on parts follow the order I ran them in:

| Part | What you do |
|---|---|
| 3 | Load the three loans into S3 and Glue, and put the policy document next to them |
| 4 | Turn on Glue catalog discovery and create the Glue connection |
| 5 | Create the Agent Context and wait for the Glue metadata to arrive |
| 6 | Put the policy behind a managed knowledge base and connect it |
| 7 | Ask the question three ways before any correction |
| 8 | Write the expert's definition onto the metric and ask again |
| 9 | Ask as a role with AWS Context permissions only |
| 10 | Hold direct edits for review, then reject a wrong one |
| 11 | Attach the Agent Context to AWS Quick (documented steps, not run) |

## What I found

- **Adding the policy document did not change my agent's answer.** Search returned a metric node named "default risk" with no definition and a document node without its text, so the agent still ran `AVG(default_risk)`.
- **`AgenticRetrieve` answered 2.75% from the same graph before any correction.** Its retrieved context included the full text of the policy document.
- **One correction fixed the agent.** After I wrote the definition onto the metric node, all three runs returned 2.75%. The correction published the moment I sent it, because no curation policy held direct edits yet.
- **A role with only AWS Context permissions could not read the data, but it could read the schema.** Search still returned the table and column names. The metric and the policy document disappeared for that role, and `AgenticRetrieve` answered with both formulas and no number.
- **The AWS Context tools are expensive to carry.** The five read-only tool definitions are 58,487 characters, so each model call of the context agent used about 15,000 input tokens, against about 900 for the table-only agent.

## What it costs

- **Bedrock, for the nine Strands agent runs:** 300,913 input and 4,381 output tokens, which is **$0.32** at the Claude Haiku 4.5 list price.
- **Athena:** the CSV is 149 bytes, and my sanity check scanned 149 bytes.
- **Not recorded:** AWS Context itself, the managed knowledge base, and the model behind `AgenticRetrieve`, whose responses carry no token counts. Check Cost Explorer a day after your run.

[Part 13](../13-clean-up/) deletes everything.

**Level:** 300. You should be comfortable with the AWS CLI, IAM policies, Python and SQL.

**Time:** my run took about 40 minutes from the first command (17:07, UTC+7) to the review gate (17:44), including a wait of about 7.5 minutes for the Glue metadata. Cleanup comes on top of that.

**Code:** every file is in [`code/`](https://github.com/anngyn/reinvent-2026-aws-context-semantic-layer/tree/main/code). This is part of a series on re:Invent 2026 launches; [workshop 1](https://anngyn.github.io/reinvent-2026-governed-fraud-agent/) builds a governed fraud-investigation agent.
