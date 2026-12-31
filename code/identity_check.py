"""Does AWS Context still apply the caller's own permissions?

The connections were created without a data access role, so AWS Context reads the table
with the caller's credentials. This creates a role that may call the AWS Context retrieval
actions on the Agent Context but has no Glue, S3 or Lake Formation permissions, assumes it,
and asks the same questions as the admin user.

  AGENT_CONTEXT_ID=ac-... GLUE_CONN=conn-... python identity_check.py
"""

import json
import os
import re
import time

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

REGION = os.environ.get("AWS_REGION", "us-east-1")
AC, CONN = os.environ["AGENT_CONTEXT_ID"], os.environ["GLUE_CONN"]
ROLE = "wsctx-analyst-context-only"
iam, sts = boto3.client("iam"), boto3.client("sts")
me = sts.get_caller_identity()
ACCOUNT = me["Account"]
AC_ARN = f"arn:aws:context:{REGION}:{ACCOUNT}:agent-context/{AC}"
TABLE_ARN = f"arn:aws:glue:{REGION}:{ACCOUNT}:table/wsctx_lending/loans"
QUESTION = "What is the average default risk of our loan portfolio?"
SQL = 'SELECT SUM("principal_usd" * "default_risk") / SUM("principal_usd") AS r FROM "' + TABLE_ARN + '"'

trust = {"Version": "2012-10-17", "Statement": [{"Effect": "Allow", "Action": "sts:AssumeRole",
         "Principal": {"AWS": me["Arn"]}}]}
policy = {"Version": "2012-10-17", "Statement": [{"Effect": "Allow", "Resource": AC_ARN, "Action": [
    "context:SearchAgentContext", "context:TraverseAgentContext", "context:AgenticRetrieve",
    "context:AgenticRetrieveStream", "context:ExecuteSql"]}]}
try:
    iam.create_role(RoleName=ROLE, AssumeRolePolicyDocument=json.dumps(trust))
    iam.put_role_policy(RoleName=ROLE, PolicyName="context-retrieval-only", PolicyDocument=json.dumps(policy))
    time.sleep(15)  # IAM propagation
except iam.exceptions.EntityAlreadyExistsException:
    pass

creds = sts.assume_role(RoleArn=f"arn:aws:iam::{ACCOUNT}:role/{ROLE}", RoleSessionName="analyst")["Credentials"]
callers = {
    "admin user": boto3.client("context", region_name=REGION, config=Config(read_timeout=360)),
    ROLE: boto3.client("context", region_name=REGION, config=Config(read_timeout=360),
                       aws_access_key_id=creds["AccessKeyId"], aws_secret_access_key=creds["SecretAccessKey"],
                       aws_session_token=creds["SessionToken"]),
}


def attempt(fn):
    try:
        r = fn()
        r.pop("ResponseMetadata", None)
        return r
    except ClientError as e:
        return {"error": e.response["Error"]["Code"], "message": e.response["Error"]["Message"]}


results = {}
for who, c in callers.items():
    sql = attempt(lambda: c.execute_sql(agentContextId=AC, connectionId=CONN,
                                        query={"sql": {"statement": SQL, "tables": [{"glueTableArn": TABLE_ARN}]}}))
    search = attempt(lambda: c.search_agent_context(agentContextId=AC, query="default risk", searchType="AUTO",
                                                    maxResults=5))
    ask = attempt(lambda: c.agentic_retrieve(agentContextId=AC, messages=[{"role": "USER", "content": QUESTION}]))
    results[who] = {
        "execute_sql": sql.get("rows") or sql,
        "search_names": [i["properties"].get("name", {}).get("stringValue") for i in search.get("items", [])]
                        or search,
        "agentic_retrieve_answer": ask.get("answer") or ask,
    }

text = re.sub(r"\b\d{12}\b", "<ACCOUNT_ID>", json.dumps(results, indent=2, default=str))
os.makedirs("outputs", exist_ok=True)
open("outputs/7-identity-check.json", "w").write(text + "\n")
print(text)
