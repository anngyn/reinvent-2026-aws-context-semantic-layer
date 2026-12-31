# Blockers

## AWS Quick: the lab account has no Quick subscription

**What I tried.** Before attaching the Agent Context to AWS Quick (plan step 3), I checked for a Quick account in us-east-1:

```
aws quicksight describe-account-subscription --aws-account-id <ACCOUNT_ID> --region us-east-1
ResourceNotFoundException: The account does not exist.
```

**Why I stopped.** Creating a Quick subscription is a sign-up on the account owner's behalf, which the workshop brief says to stop at and report.

**What the owner must do.** Decide whether to subscribe the lab account to AWS Quick in us-east-1 (or us-west-2 / eu-west-1, the other Regions where an Agent Context can be attached), with an administrator user. Then part 11 of the workshop can be run as written:

1. Re-run parts 3 to 6 to recreate the Agent Context, and part 8 to write the corrected metric (everything was deleted at the end of the run).
2. Attach it from the AWS Context console (Actions, Use with AWS Quick) or from the Quick admin page (AWS Resources, AWS Context, Add Agent Context).
3. Grant `aws-quicksight-context-role-v0` read access to `wsctx_lending.loans` with an inline policy, because both connections use caller credentials.
4. For per-user checks, set up Lake Formation on the table and trusted identity propagation for Quick.

**Status.** Part 11 is documented from the AWS Context and AWS Quick guides only, and says so on the page. Everything else in the workshop was run.
