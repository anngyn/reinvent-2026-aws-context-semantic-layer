---
title: "Clean up"
weight: 13
chapter: false
pre: "<b>13. </b>"
---

[`cleanup.sh`](https://github.com/anngyn/reinvent-2026-aws-context-semantic-layer/blob/main/code/cleanup.sh) deletes everything in dependency order and checks most deletions with a `get` or `head` call that must fail:

```bash
AC=ac-... GLUE_CONN=conn-... KB_CONN=conn-... KB_ID=... ./cleanup.sh
```

The order matters in two places. The Agent Context goes before the connections, because a connection that is still mapped can't be deleted. Each IAM role's inline policies go before the role.

1. Curation policy `wsctx-review-direct-edits`: disassociate from the Agent Context, then delete.
2. Agent Context `wsctx-lending`.
3. Both connections.
4. The knowledge base's data source, then the knowledge base.
5. IAM roles `wsctx-glue-ingestion-role`, `wsctx-kb-service-role`, `wsctx-kb-ingestion-role` and `wsctx-analyst-context-only`.
6. Athena workgroup `wsctx-wg`, Glue table and database, the S3 bucket and its objects.
7. Glue catalog discovery back to `OPTED_OUT`.

## My output

```
deleted: agent context ac-dfaf3186848b4065b2b82c31e8183408
deleted: connection conn-b7a418f535824b3193cfc933121f0944
deleted: connection conn-a16aff3e0461441f8fdcb7034b4c3c3d
DELETING
... (16 DELETING lines in all, one per 10-second poll)
deleted: knowledge base DVPY7L3RYA
deleted: iam role wsctx-glue-ingestion-role
deleted: iam role wsctx-kb-service-role
deleted: iam role wsctx-kb-ingestion-role
deleted: iam role wsctx-analyst-context-only
deleted: athena workgroup wsctx-wg
deleted: glue database wsctx_lending
deleted: s3 bucket wsctx-data-<account>-us-east-1
glue catalog discovery: OPTED_OUT
```

The Agent Context and both connections printed no status while the script waited, so they were already gone at its first check. The knowledge base reported `DELETING` 16 times at 10-second intervals, so it took at least 160 seconds.

## One deletion the output doesn't show

The script deletes the curation policy, but it prints nothing for it and doesn't check it. My output therefore can't prove the policy is gone. Check it yourself; this should print an empty list:

```bash
aws context list-curation-policies --query "items[?name=='wsctx-review-direct-edits']"
```

Nothing else in this workshop keeps running or billing. The data source and ingestion job belong to the knowledge base, which is deleted, and the Quick part created nothing.
