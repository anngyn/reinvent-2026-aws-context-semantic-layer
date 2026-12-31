"""Hold direct edits for review, then try a wrong "correction" and reject it.

1. Create and publish a curation policy that holds every DIRECT_MODIFICATION changeset.
2. Associate it with the Agent Context.
3. Send an edit that would switch the metric back to a simple average.
4. Show that it is PENDING, that search still returns the reviewed definition, and reject it.

  AGENT_CONTEXT_ID=ac-... python review_gate.py
"""

import json
import os
import re
import time

import boto3

REGION = os.environ.get("AWS_REGION", "us-east-1")
AC = os.environ["AGENT_CONTEXT_ID"]
ctx = boto3.client("context", region_name=REGION)
log = []


def show(step, obj):
    obj = {k: v for k, v in obj.items() if k != "ResponseMetadata"}
    log.append({"step": step, **obj})
    print(step, json.dumps(obj, default=str)[:600])


POLICY = """forbid (
  principal,
  action == AWS::Context::Action::"PublishChangeSet",
  resource is AWS::Context::ChangeSet
)
when { resource has generatedBy && resource.generatedBy == AWS::Context::Activity::"DIRECT_MODIFICATION" };"""

existing = [x for x in ctx.list_curation_policies()["items"] if x["name"] == "wsctx-review-direct-edits"]
p = existing[0] if existing else ctx.create_curation_policy(
    name="wsctx-review-direct-edits", policyDocument=POLICY,
    description="Hold manual edits for a credit risk reviewer", autoRejectAfterSeconds=86400)
show("create_curation_policy", {k: p[k] for k in ("id", "status", "lastPublishedVersion") if k in p})
# A new policy is a DRAFT; publishing a version (with its revisionId) is what makes it enforced.
v = ctx.create_curation_policy_version(curationPolicyId=p["id"], revisionId=p["revisionId"])
v = {k: v[k] for k in ("id", "status", "lastPublishedVersion") if k in v}
show("create_curation_policy_version", v)
a = ctx.associate_curation_policy(agentContextId=AC, curationPolicyId=p["id"])
show("associate_curation_policy", a)
time.sleep(10)


def metric_description():
    for it in ctx.search_agent_context(agentContextId=AC, query="default risk metric", searchType="AUTO",
                                       maxResults=5)["items"]:
        if it["properties"].get("nodeType", {}).get("stringValue") == "AWS::CONTEXT::METRIC":
            return it["nodeId"], it["properties"].get("description", {}).get("stringValue", "")


metric, before = metric_description()
s = lambda x: {"stringValue": x}
cs = ctx.create_change_set(agentContextId=AC, operations=[{"update": {
    "entity": {"nodeId": metric},
    "properties": {"nodeType": s("AWS::CONTEXT::METRIC"), "metricId": s(metric.split(":", 1)[1]),
                   "description": s("Portfolio default risk is the simple average AVG(default_risk).")}}}])
show("create_change_set (wrong correction)", cs)

time.sleep(20)
proposals = ctx.list_curation_proposals(agentContextId=AC, status="PENDING_REVIEW")["items"]
show("list_curation_proposals PENDING_REVIEW", {"items": proposals})
prop = next(x for x in proposals if x["changeSetId"] == cs["id"])
detail = ctx.get_curation_proposal(agentContextId=AC, curationProposalId=prop["id"])
show("get_curation_proposal", {k: detail[k] for k in ("id", "status", "generatedBy", "triggeringPolicies", "expiresAt")})

_, during = metric_description()
show("metric description while the change is pending", {"unchanged": during == before, "description": during})

r = ctx.reject_curation_proposal(agentContextId=AC, curationProposalId=prop["id"], revisionId=detail["revisionId"])
show("reject_curation_proposal", {k: r[k] for k in ("id", "status") if k in r})
show("change set after reject", {k: v for k, v in ctx.get_change_set(agentContextId=AC, changeSetId=cs["id"]).items()
                                 if k in ("id", "status", "generatedBy")})

text = re.sub(r"\b\d{12}\b", "<ACCOUNT_ID>", json.dumps(log, indent=2, default=str))
open("outputs/8-review-gate.json", "w").write(text + "\n")
