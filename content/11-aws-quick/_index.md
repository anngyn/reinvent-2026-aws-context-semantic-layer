---
title: "Attach the Agent Context to AWS Quick"
weight: 11
chapter: false
pre: "<b>11. </b>"
---

{{% notice warning %}}
**Not run.** The lab account has no AWS Quick subscription:

```
aws quicksight describe-account-subscription --aws-account-id $ACCOUNT_ID --region us-east-1
ResourceNotFoundException: The account does not exist.
```

Creating a Quick subscription is a sign-up, which the owner of the account has to do. [BLOCKERS.md](https://github.com/anngyn/reinvent-2026-aws-context-semantic-layer/blob/main/BLOCKERS.md) has the details. The steps below come from the [AWS Context guide](https://docs.aws.amazon.com/context/latest/userguide/use-aws-context-from-quick.html) and the [AWS Quick guide](https://docs.aws.amazon.com/quick/latest/userguide/connect-agent-context.html). I have not seen any of them work.
{{% /notice %}}

The plan's third step was to attach this workshop's Agent Context to AWS Quick and confirm that per-user permissions still apply. Part 9 showed how AWS Context treats a caller without data access. Quick adds one more caller in the middle.

## Before you start

- A Quick account in us-east-1, us-west-2 or eu-west-1, the same Region as the Agent Context.
- The Agent Context with its connections synced, and its ARN.
- Quick administrator access.

## Attach it

From the AWS Context console:

1. Open **Agent Contexts** and select `wsctx-lending`.
2. Choose **Actions**, then **Use with AWS Quick**.
3. Choose **Continue with AWS Quick**.
4. When Quick opens, choose **Save**.

Or from Quick:

1. Sign in to Quick as an administrator.
2. Open the admin page for the Agent Context's Region: `https://us-east-1.quicksight.aws.amazon.com/sn/account/<account-name>/admin/landing`.
3. Choose **AWS Resources**, find **AWS Context**, and choose **Add Agent Context**.
4. Enter the Agent Context ARN and choose **Save**.

The guide says the Agent Context tools can take up to 15 minutes to appear in Quick chat. Each user can then turn the search, explore and ask capabilities on or off under **Customize**, **Connectors**, **AWS Context**, and choose **Ask each time**, **Always allow** or **Always deny** for each.

## Why this workshop's connections would return nothing at first

Quick calls AWS Context through a Quick-managed role, `aws-quicksight-context-role-v0`, which has permissions to AWS Context only. Both connections in this workshop use caller credentials (part 4), and on the Quick path that role is the caller. So the Glue connection would return no rows in Quick until the role can read the table. Part 9 showed the error a role without that access gets.

The guide says to grant the access as an **inline** policy on `aws-quicksight-context-role-v0`, because a managed policy can stop Quick from updating the role later. It also warns that every Quick user in the account goes through this one role, so what you grant it applies to all of them, except where the data source enforces the individual user's identity.

## Per-user permissions

Quick passes the signed-in user's identity to AWS Context with trusted identity propagation. According to the guide, AWS Context then applies the knowledge base's access control lists and the Lake Formation permissions on Glue tables for that user. If the Quick account uses IAM Identity Center, either turn on the simplified trusted identity propagation experience in the Identity Center settings, or create an identity propagation configuration:

```bash
aws quicksight list-identity-propagation-configs --aws-account-id $ACCOUNT_ID --region us-east-1
aws quicksight update-identity-propagation-config --aws-account-id $ACCOUNT_ID \
  --service GLUE_DATA_CATALOG --region us-east-1
```

Without one, the guide says AWS Context returns only public documents, or none at all, to Identity Center users. This workshop did not set up Lake Formation, so per-user filtering of the loans table would need that first.

## What I would test once the account has Quick

1. Attach `wsctx-lending` and ask the same question in Quick chat, before granting the Quick role anything. I'd expect no number, as in part 9.
2. Add an inline policy for `wsctx_lending.loans` to the Quick role and ask again. I'd expect 2.75% with a citation of the policy.
3. Register the table with Lake Formation, grant it to one Quick user and not another, and ask as both.
4. Check whether a user without access to the knowledge base still sees the policy, given that the role in part 9 lost it.

**My take.** This is the part I couldn't run, so this opinion rests on the guide and on part 9. The decision that matters for Quick was made in part 4: with caller credentials, one shared Quick role reads the data for every user, and for the Glue table only Lake Formation can tell one user from another. For a loan book I'd set up Lake Formation and identity propagation before attaching the Agent Context, and test step 4 above before trusting that the business rule reaches everyone who can see the numbers.
