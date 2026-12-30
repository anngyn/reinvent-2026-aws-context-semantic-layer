# reinvent-2026-aws-context-semantic-layer

**Status: work in progress.** Nothing here has been run yet. Code and results will be added as each step is tested in a sandbox account.

Part of a series on re:Invent 2026 launches. The first one, a governed fraud-investigation agent built on Athena DuckDB, IAM agent identity, Aurora branching, and AWS Greenlight, is in [reinvent-2026-governed-fraud-agent](https://github.com/anngyn/reinvent-2026-governed-fraud-agent).

## Launch

AWS Context, and AWS Context in AWS Quick (GA)

## Problem

An agent can find the right table and still give a confidently wrong answer, because the business rule lives in documents and people's heads. The recap's example: three loans, $1,000,000 at 2% risk and two of $10,000 at 40%. A simple average says about 27%; the bank weights by loan size, which gives 2.7%.

## Plan

1. Rebuild the loan example with a Glue table and a short policy document, and ask an agent the question with and without AWS Context.
2. Record an expert correction and check that the answer changes and traces back to its source.
3. Attach the agent context to AWS Quick and confirm that per-user permissions still apply.

## Notes

- Region, cost, and anything that did not work as documented will be recorded here once it has been run.
- Account IDs and other identifiers are replaced with placeholders before anything is committed.
