"""Ask a Strands agent (Claude Haiku 4.5 on Amazon Bedrock) a question about the loan book.

  python agent.py table   "What is the average default risk of our loan portfolio?"
  python agent.py context "What is the average default risk of our loan portfolio?"

`table`   : the agent can read the Glue schema and run SQL through Athena. No AWS Context.
`context` : the agent gets read-only AWS Context tools over MCP (signed with SigV4).

Each run is saved to outputs/<label>.json with the answer, every tool call, tokens and time.
"""

import json
import os
import re
import sys
import time

import boto3
from botocore.config import Config
from mcp_proxy_for_aws.client import aws_iam_streamablehttp_client
from strands import Agent, tool
from strands.models import BedrockModel
from strands.tools.mcp import MCPClient

REGION = os.environ.get("AWS_REGION", "us-east-1")
MODEL_ID = os.environ.get("MODEL_ID", "us.anthropic.claude-haiku-4-5-20251001-v1:0")
AGENT_CONTEXT_ID = os.environ.get("AGENT_CONTEXT_ID", "")
DATABASE, TABLE, WORKGROUP = "wsctx_lending", "loans", "wsctx-wg"
MCP_ENDPOINT = f"https://context-mcp.{REGION}.api.aws/mcp"
# Read-only tools. The server also offers AcceptCurationProposal, CreateChangeSet, PutTrace, ...
# An analyst agent has no business approving changes to the context it reads.
READ_ONLY_TOOLS = {
    "context___SearchAgentContext",
    "context___TraverseAgentContext",
    "context___AgenticRetrieve",
    "context___ExecuteSql",
    "context___GetAgentContext",
}

BASE_PROMPT = (
    "You are a data analyst at a commercial bank. Answer questions about the bank's loan book "
    "with your tools. Look at the data before you answer, and give a number."
)

retry = Config(retries={"max_attempts": 10, "mode": "adaptive"}, read_timeout=360)
glue = boto3.client("glue", region_name=REGION)
athena = boto3.client("athena", region_name=REGION)


@tool
def describe_table() -> str:
    """Return the name, description and columns (with comments) of the loans table."""
    t = glue.get_table(DatabaseName=DATABASE, Name=TABLE)["Table"]
    cols = [{"name": c["Name"], "type": c["Type"], "comment": c.get("Comment", "")}
            for c in t["StorageDescriptor"]["Columns"]]
    return json.dumps({"table": f"{DATABASE}.{TABLE}", "description": t.get("Description", ""),
                       "columns": cols})


@tool
def run_sql(sql: str) -> str:
    """Run one read-only SELECT statement on Amazon Athena and return the rows as JSON.

    Args:
        sql: A single SELECT statement, for example SELECT * FROM wsctx_lending.loans
    """
    if not re.match(r"^\s*(select|with)\b", sql, re.I) or ";" in sql.strip().rstrip(";"):
        return "Only a single SELECT statement is allowed."
    qid = athena.start_query_execution(QueryString=sql, WorkGroup=WORKGROUP,
                                       QueryExecutionContext={"Database": DATABASE})["QueryExecutionId"]
    while True:  # StartQueryExecution accepts bad SQL; only the status shows the failure
        st = athena.get_query_execution(QueryExecutionId=qid)["QueryExecution"]["Status"]
        if st["State"] in ("SUCCEEDED", "FAILED", "CANCELLED"):
            break
        time.sleep(0.5)
    if st["State"] != "SUCCEEDED":
        return f"{st['State']}: {st.get('StateChangeReason', '')}"
    rows = athena.get_query_results(QueryExecutionId=qid, MaxResults=100)["ResultSet"]["Rows"]
    data = [[c.get("VarCharValue") for c in r["Data"]] for r in rows]
    return json.dumps({"columns": data[0], "rows": data[1:]})


def context_tools(client: MCPClient):
    """List every page of tools (Strands returns only the first page) and keep the read-only ones."""
    tools, token = [], None
    while True:
        page = client.list_tools_sync(pagination_token=token)
        tools += [t for t in page if t.tool_name in READ_ONLY_TOOLS]
        token = page.pagination_token
        if not token:
            return tools


def transcript(agent: Agent) -> list:
    """Every tool call with its input and the start of its result."""
    calls, results = [], {}
    for m in agent.messages:
        for c in m["content"]:
            if "toolResult" in c:
                r = c["toolResult"]
                text = " ".join(x.get("text", json.dumps(x.get("json", ""))) for x in r["content"])
                results[r["toolUseId"]] = {"status": r.get("status"), "result": text[:4000]}
    for m in agent.messages:
        for c in m["content"]:
            if "toolUse" in c:
                u = c["toolUse"]
                calls.append({"tool": u["name"], "input": u["input"], **results.get(u["toolUseId"], {})})
    return calls


def run(mode: str, question: str, label: str) -> dict:
    model = BedrockModel(model_id=MODEL_ID, region_name=REGION, temperature=0, boto_client_config=retry)
    start = time.time()
    if mode == "table":
        agent = Agent(model=model, tools=[describe_table, run_sql], system_prompt=BASE_PROMPT,
                      callback_handler=None)
        result = agent(question)
    else:
        if not AGENT_CONTEXT_ID:
            sys.exit("set AGENT_CONTEXT_ID")
        prompt = (BASE_PROMPT + f" Your tools read the bank's AWS Context. Pass agentContextId="
                  f"{AGENT_CONTEXT_ID} in every tool call.")
        factory = lambda: aws_iam_streamablehttp_client(endpoint=MCP_ENDPOINT, aws_region=REGION,
                                                        aws_service="context-mcp")
        with MCPClient(factory) as mcp:
            agent = Agent(model=model, tools=context_tools(mcp), system_prompt=prompt,
                          callback_handler=None)
            result = agent(question)
    usage = result.metrics.accumulated_usage
    out = {
        "label": label, "mode": mode, "model": MODEL_ID, "region": REGION, "question": question,
        "answer": str(result).strip(),
        "seconds": round(time.time() - start, 1),
        "model_calls": result.metrics.cycle_count,
        "input_tokens": usage["inputTokens"], "output_tokens": usage["outputTokens"],
        "tool_calls": transcript(agent),
    }
    os.makedirs("outputs", exist_ok=True)
    text = json.dumps(out, indent=2, default=str)
    text = re.sub(r"\b\d{12}\b", "<ACCOUNT_ID>", text)  # scrub account IDs before saving
    with open(f"outputs/{label}.json", "w") as f:
        f.write(text + "\n")
    return out


if __name__ == "__main__":
    mode = sys.argv[1]
    question = sys.argv[2] if len(sys.argv) > 2 else "What is the average default risk of our loan portfolio?"
    label = sys.argv[3] if len(sys.argv) > 3 else mode
    o = run(mode, question, label)
    print(f"[{label}] {o['seconds']} s, {o['model_calls']} model calls, "
          f"{o['input_tokens']} in / {o['output_tokens']} out tokens")
    for c in o["tool_calls"]:
        print("  tool:", c["tool"], json.dumps(c["input"])[:300])
    print("\nANSWER:\n" + o["answer"])
