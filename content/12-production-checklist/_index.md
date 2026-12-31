---
title: "Production checklist"
weight: 12
chapter: false
pre: "<b>12. </b>"
---

Each item comes from something that happened in this run.

**Setup**

- Build in us-east-1, us-west-2 or eu-west-1, the only Regions with AWS Context, and keep the Agent Context and any Quick account in the same one.
- Name built-in ontologies by their managed ARN, such as `arn:aws:context:us-east-1::ontology/data`. A bare `data` is rejected as a custom ontology on a Glue connection.
- Treat a non-empty search as the readiness check. The Agent Context was `ACTIVE` about six and a half minutes before the Glue metadata arrived.
- Bind a knowledge base connection and its mapping before you sync the data source, and send every existing mapping with `UpdateAgentContext`, which replaces the list.
- If you turn on Glue catalog discovery for this, record its previous value and restore it when you're done.

**The graph**

- Review every metric node that extraction creates. Mine had a name and no definition. Write the formula, the columns, and the policy it comes from into the description, and add `MAPS_TO` edges to the columns.
- On an entity that came from a source, curators can change only `description` and `curationStatus`, so plan for definitions to live in the description.
- Test with the consumer you will ship. My search-and-SQL agent and `AgenticRetrieve` read different things from the same graph and gave different answers until the metric was corrected.

**Corrections**

- Associate a published curation policy that holds `DIRECT_MODIFICATION` changesets before anyone writes a correction. The default policy published mine at once.
- Publish the policy's first version. A new curation policy is a `DRAFT` and holds nothing.
- Set `autoRejectAfterSeconds`, so proposals don't wait forever.
- Keep `CreateChangeSet`, `AcceptCurationProposal` and the other write tools out of analyst agents' tool lists, and keep accept and reject away from the roles agents run as.

**Access**

- Decide the credential model per connection. With caller credentials, each caller's own IAM permissions decide what `ExecuteSql` can read, and a shared front end such as Quick needs its role granted access.
- Assume that table and column names, comments and lineage are readable by anyone who can search the Agent Context, whatever their Glue permissions.
- Give every role that can query the data read access to the knowledge base that holds its rules, and test it. In part 9 the metric and the policy disappeared for a role without it.
- For Quick, set up trusted identity propagation and Lake Formation before you attach the Agent Context.

**Agents and cost**

- Read every page of `tools/list`. Strands' `list_tools_sync()` returns only the first page, 4 of 18 tools.
- Budget for the tool definitions. Five read-only AWS Context tools were 58,487 characters, about 15,000 input tokens per model call.
- Scrub account IDs from saved outputs with something stronger than `\b\d{12}\b`, which misses IDs inside URL-encoded node IDs.
