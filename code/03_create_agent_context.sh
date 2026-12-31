#!/usr/bin/env bash
# Creates the Agent Context over the Glue connection, using the built-in Data
# ontology (by its managed ARN: the bare ID "data" is rejected), and waits until it is ACTIVE. Prints the ID, ARN and MCP URL.
set -euo pipefail
export AWS_REGION=${AWS_REGION:-us-east-1}
GLUE_CONN=${GLUE_CONN:?set GLUE_CONN to the connection id from 02_glue_connection.sh}

AC=$(aws context create-agent-context --cli-input-json "{
  \"name\": \"wsctx-lending\",
  \"description\": \"Commercial loan book and credit risk policy\",
  \"connectionMappings\": [
    {\"connectionId\": \"$GLUE_CONN\", \"ontologyMappings\": [{\"ontologyId\": \"arn:aws:context:$AWS_REGION::ontology/data\"}]}
  ]
}" --query id --output text)
echo "agent context: $AC"

start=$(date +%s)
while true; do
  s=$(aws context get-agent-context --agent-context-id "$AC" --query status --output text)
  echo "$(( $(date +%s) - start ))s $s"
  [ "$s" = "ACTIVE" ] && break
  [ "$s" = "FAILED" ] && exit 1
  sleep 15
done
aws context get-agent-context --agent-context-id "$AC" --query '{id:id,arn:arn,mcp:mcpServerUrl,encryption:encryptionConfig.encryptionMode}'
