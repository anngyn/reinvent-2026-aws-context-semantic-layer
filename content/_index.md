---
title: "Give Agents Business Context with AWS Context"
weight: 1
chapter: false
---

# Give Agents Business Context with AWS Context

An agent can find the right table, write valid SQL, and still give a confident wrong answer, because the rule that defines the number lives in a policy document. This workshop rebuilds the loan example from the re:Invent 2026 recap on AWS Context and asks the same question four ways:

| Who answered "What is the average default risk of our loan portfolio?" | Answer |
|---|---|
| A Strands agent with the Glue schema and Athena, no AWS Context (3 runs) | 27.3% every time |
| The same agent with AWS Context search and SQL tools (3 runs) | 27.3% every time |
| AWS Context `AgenticRetrieve`, one call | 2.75%, citing the policy |
| The agent with AWS Context tools, after one expert correction (3 runs) | 2.75% every time |

The bank's policy says 2.75%.

I ran every hands-on part on 31 December 2026 in us-east-1, with Claude Haiku 4.5 on Amazon Bedrock. The real outputs of every run are in [`code/outputs/`](https://github.com/anngyn/reinvent-2026-aws-context-semantic-layer/tree/main/code/outputs). The AWS Quick part is written from the documentation only, because the lab account has no Quick subscription.

{{< children />}}
