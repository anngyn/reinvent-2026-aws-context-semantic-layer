---
title: "Load the loan book and the policy"
weight: 3
chapter: false
pre: "<b>3. </b>"
---

The data is three rows on purpose. You can check both formulas by hand, and the gap between them is large enough that a wrong answer is obvious.

## The two files

[`data/loans.csv`](https://github.com/anngyn/reinvent-2026-aws-context-semantic-layer/blob/main/code/data/loans.csv):

```
loan_id,borrower,principal_usd,default_risk
L-001,Northwind Logistics,1000000,0.02
L-002,Contoso Bakery,10000,0.40
L-003,Fabrikam Florist,10000,0.40
```

[`data/credit-risk-reporting-policy.md`](https://github.com/anngyn/reinvent-2026-aws-context-semantic-layer/blob/main/code/data/credit-risk-reporting-policy.md) is the rule the risk team follows. The part that matters:

```
The default risk of a portfolio, or of any group of loans, is the exposure-weighted
average of each loan's default risk, weighted by loan size:

    portfolio default risk = sum(principal_usd * default_risk) / sum(principal_usd)

Never report a simple (unweighted) average of `default_risk`. ...

When someone asks for the "average risk" or "average default risk" of the portfolio,
they mean the exposure-weighted figure defined here.
```

## Create the bucket and the Glue table

[`01_setup_data.sh`](https://github.com/anngyn/reinvent-2026-aws-context-semantic-layer/blob/main/code/01_setup_data.sh) creates the bucket `wsctx-data-<account>-us-east-1` with public access blocked, uploads the CSV to `tables/loans/` and the policy to `policies/`, and registers the table `wsctx_lending.loans` in the Glue Data Catalog:

```bash
./01_setup_data.sh
# bucket=wsctx-data-<account>-us-east-1 database=wsctx_lending table=loans
```

The table is a CSV external table that skips the header line. Each column has a comment, the way a careful data engineer would document it:

| Column | Type | Comment |
|---|---|---|
| `loan_id` | string | Loan identifier |
| `borrower` | string | Borrower name |
| `principal_usd` | bigint | Loan principal in US dollars |
| `default_risk` | double | Probability that the loan defaults in the next 12 months, from 0 to 1 |

None of this metadata says how to average `default_risk` across loans. That is the gap the rest of the workshop is about.

The script calls `create-bucket` without a location constraint, which works in us-east-1. I didn't run it in the other two AWS Context Regions.

## An Athena workgroup for the table-only agent

The table-only agent in part 7 runs SQL through an Athena workgroup named `wsctx-wg`. My run created it at the same time as the bucket, but the command is not in the repo. `agent.py` does not pass a result location, so create the workgroup with a query result location of its own.

## Check both numbers before any agent does

Before asking an agent, I ran both formulas in Athena (the query is not saved as a script):

| Formula | Result |
|---|---|
| `AVG(default_risk)` | 0.27333 |
| `SUM(principal_usd * default_risk) / SUM(principal_usd)` | 0.027451 |

The query scanned 149 bytes and took 565 ms. From here on, 27.3% is the wrong answer and 2.75% is the right one.

**My take.** Every column here has a clear comment, and the metadata still doesn't say how to average. That's normal: a column describes one loan, and the rule describes a portfolio. I'd expect real catalogs to have the same gap, so the policy document has to be part of what the agent reads.
