---
title: "Create the Agent Context"
weight: 5
chapter: false
pre: "<b>5. </b>"
---

An Agent Context maps one or more connections, each to one or more ontologies. The Glue connection gets the built-in **Data** ontology, which models databases, tables and columns.

## Create it

[`03_create_agent_context.sh`](https://github.com/anngyn/reinvent-2026-aws-context-semantic-layer/blob/main/code/03_create_agent_context.sh):

```bash
aws context create-agent-context --cli-input-json "{
  \"name\": \"wsctx-lending\",
  \"description\": \"Commercial loan book and credit risk policy\",
  \"connectionMappings\": [
    {\"connectionId\": \"$GLUE_CONN\",
     \"ontologyMappings\": [{\"ontologyId\": \"arn:aws:context:us-east-1::ontology/data\"}]}
  ]
}"
```

My first version passed `"ontologyId": "data"` and was refused:

```
ValidationException: Custom ontologies are supported only on Bedrock Knowledge Base
connections, but connection ... is type GLUE_DATA_CATALOG.
```

`data` is the built-in ontology, but a bare ID is treated as a custom one. Name a built-in ontology by its managed ARN, which has no account ID: `arn:aws:context:us-east-1::ontology/data`.

With the ARN, the Agent Context was `ACTIVE` after 67 seconds (the script polls every 15 seconds). Its `mcpServerUrl` came back `null`; I had not set up an identity provider sign-in. The agents in this workshop use the Region's MCP endpoint with SigV4 instead (part 7).

```bash
export AC=ac-...
```

## ACTIVE does not mean the graph has content

Search returned an empty list for several minutes. The Glue metadata arrives as changesets, and in my run they came well after the Agent Context was created:

| Event (UTC+7) | Time |
|---|---|
| Agent Context created | 17:19:19 |
| `ACTIVE` | 67 seconds later |
| Glue changesets published | 17:26:58 to 17:27:13 |

That's about 7.5 minutes from creation until the Glue metadata was in the graph. Wait for a search result before you go on:

```bash
aws context search-agent-context --agent-context-id "$AC" \
  --search-query "loans" --search-type AUTO
```

Two CLI details to know: the search text goes in `--search-query`, because `--query` is the CLI's own JMESPath option for filtering output, and `--search-type` is required.

Once the changesets were in, the graph held the database, the table, its four columns with their comments, and two lineage nodes: the table's S3 location, and a job described as "Created by" the IAM user who created the table.

**My take.** Two things slowed me down, and neither is hard once you know it. The error message calls the built-in ontology "custom", which sent me looking for an ontology I hadn't made. And `ACTIVE` arrived about six and a half minutes before the graph had anything in it. I'd use a non-empty search as the readiness check in any script or pipeline that creates an Agent Context, and never the status field.
