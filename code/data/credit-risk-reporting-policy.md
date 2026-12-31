# Credit Risk Reporting Policy (CRP-7)

Owner: Chief Risk Officer. Applies to every report, dashboard, and answer about the commercial loan book.

## Portfolio default risk

The default risk of a portfolio, or of any group of loans, is the exposure-weighted average of each loan's default risk, weighted by loan size:

    portfolio default risk = sum(principal_usd * default_risk) / sum(principal_usd)

`principal_usd` and `default_risk` are columns of the `loans` table in the `wsctx_lending` database.

Never report a simple (unweighted) average of `default_risk`. A simple average gives a $10,000 loan the same weight as a $1,000,000 loan and overstates the risk of a book that is mostly large, safe loans.

When someone asks for the "average risk" or "average default risk" of the portfolio, they mean the exposure-weighted figure defined here.
