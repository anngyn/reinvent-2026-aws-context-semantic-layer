"""Record a credit-risk expert's correction in the Agent Context.

Extraction from the policy document produced a `default risk` metric node with a name and
nothing else, so an agent that searches the graph finds the metric but not how to compute it.
The correction writes the definition onto that node and links it to the two columns it uses.
It is a changeset with origin DIRECT_MODIFICATION; the curation policies decide whether it
publishes at once or waits for review.

  AGENT_CONTEXT_ID=ac-... python correct_metric.py
"""

import json
import os
import re
import sys

import boto3

REGION = os.environ.get("AWS_REGION", "us-east-1")
AC = os.environ["AGENT_CONTEXT_ID"]
ctx = boto3.client("context", region_name=REGION)
account = boto3.client("sts").get_caller_identity()["Account"]


def find(query, node_type, name):
    items = ctx.search_agent_context(agentContextId=AC, query=query, searchType="AUTO",
                                     maxResults=20)["items"]
    for it in items:
        p = it.get("properties", {})
        if (p.get("nodeType", {}).get("stringValue") == node_type
                and p.get("name", {}).get("stringValue") == name):
            return it["nodeId"]
    sys.exit(f"no {node_type} named {name!r}")


metric = find("default risk metric", "AWS::CONTEXT::METRIC", "default risk")
principal = find("principal_usd", "AWS::CONTEXT::COLUMN", "principal_usd")
risk = find("default_risk", "AWS::CONTEXT::COLUMN", "default_risk")

definition = (
    "Portfolio default risk (policy CRP-7). Exposure-weighted average of default_risk, weighted "
    "by loan size: SUM(principal_usd * default_risk) / SUM(principal_usd) over "
    "wsctx_lending.loans. 'Average default risk' of the portfolio always means this figure. "
    "Never report AVG(default_risk): it gives a $10,000 loan the same weight as a $1,000,000 loan."
)
s = lambda v: {"stringValue": v}
ops = [
    {"update": {"entity": {"nodeId": metric}, "properties": {
        "nodeType": s("AWS::CONTEXT::METRIC"),  # required even on an update
        "metricId": s(metric.split(":", 1)[1]),  # and the key the node ID is built from
        "description": s(definition),
        # Only description (or curationStatus) may change on an entity that came from a source:
        # adding "expression" or "source" here is rejected with a ValidationException.
    }}},
    {"put": {"entity": {"edgeId": {"from": metric, "to": principal}},
             "properties": {"edgeType": s("AWS::CONTEXT::MAPS_TO")}}},
    {"put": {"entity": {"edgeId": {"from": metric, "to": risk}},
             "properties": {"edgeType": s("AWS::CONTEXT::MAPS_TO")}}},
]
r = ctx.create_change_set(agentContextId=AC, operations=ops)
r.pop("ResponseMetadata", None)
print(re.sub(r"\b\d{12}\b", "<ACCOUNT_ID>", json.dumps({"metric": metric, **r}, indent=2)))
