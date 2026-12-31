---
title: "Add the policy through a knowledge base"
weight: 6
chapter: false
pre: "<b>6. </b>"
---

AWS Context reads documents through Amazon Bedrock knowledge bases. The policy goes into a managed knowledge base, the knowledge base gets its own AWS Context connection, and the connection is mapped into the Agent Context with the built-in **Business Process** ontology.

**Order matters.** The knowledge base sends content to AWS Context when a data source syncs. So bind the connection and the mapping first, and sync last. [`04_policy_knowledge_base.sh`](https://github.com/anngyn/reinvent-2026-aws-context-semantic-layer/blob/main/code/04_policy_knowledge_base.sh) runs these steps in that order:

| Step | What it creates | Result in my run |
|---|---|---|
| 1 | `wsctx-kb-service-role`, which Bedrock uses to read `s3://<bucket>/policies/*` | created |
| 2 | Managed knowledge base `wsctx-policies` (managed embeddings) and an S3 data source limited to the `policies/` prefix | knowledge base `ACTIVE` in 6 s, data source `AVAILABLE` |
| 3 | `wsctx-kb-ingestion-role`, which may ingest from this one knowledge base only | created |
| 4 | Connection `wsctx-policy-docs` of type `BEDROCK_KNOWLEDGE_BASE` | `ACTIVE` |
| 5 | Mapping of the new connection into the Agent Context | `ACTIVE` |
| 6 | Ingestion job on the data source | `COMPLETE` after 137 s, 1 document |

```bash
AC=$AC ./04_policy_knowledge_base.sh
# ...
# KB_ID=... DS_ID=... KB_CONN=conn-...
```

## Two details in the script

The knowledge base is the managed type with managed embeddings, so the script creates no vector store:

```bash
aws bedrock-agent create-knowledge-base --name wsctx-policies \
  --role-arn "arn:aws:iam::$ACCOUNT_ID:role/wsctx-kb-service-role" \
  --knowledge-base-configuration '{"type":"MANAGED","managedKnowledgeBaseConfiguration":{"embeddingModelType":"MANAGED"}}'
```

`UpdateAgentContext` replaces the whole list of connection mappings. To add the knowledge base, the script reads the current mappings, appends the new one with the Business Process ontology (`arn:aws:context:us-east-1::ontology/business-process`), and sends both. If you send only the new mapping, you drop the Glue connection.

## The script stopped once

My first run stopped after the knowledge base became `ACTIVE`, at the data source step, with no error message in its output. The data source had been created and was `AVAILABLE`, so I ran steps 3 to 6 by hand with the knowledge base and data source IDs. I don't know why it stopped. If yours does the same, don't re-run the whole script: its first `create-role` fails once the role exists, and `set -e` stops it there. Set `KB_ID` and `DS_ID` and continue from step 3.

## What extraction made of the policy

The ingestion job's document reached the graph as one extraction changeset, published at 17:28:02 (UTC+7). It added three things:

- a **DOCUMENT** node for `credit-risk-reporting-policy.md`,
- a **METRIC** node named `default risk`,
- a **RELATED_TO** edge from the metric to the document.

The metric is the right idea: the policy does define a metric called default risk. But this is the whole node as `AgenticRetrieve` returned it later:

```json
"properties": {
  "name":     {"stringValue": "default risk"},
  "metricId": {"stringValue": "ea0cf19a150d7b6f"},
  "nodeType": {"stringValue": "AWS::CONTEXT::METRIC"},
  "aws:context:connection-arns": {"stringValue": "[\"arn:aws:context:us-east-1:<ACCOUNT_ID>:connection/conn-...\"]"}
}
```

It has a name and no definition. The formula, the columns it uses, and the instruction never to report a simple average stayed in the document.

**My take.** Extraction did the part I expected to be hard: it recognized that the policy defines a metric and linked the two. It dropped the one line an agent needed, the formula. I'd treat every metric node that extraction creates as a draft that a domain expert has to complete, and part 7 shows what happens if nobody does.
