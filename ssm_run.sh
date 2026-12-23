#!/bin/bash
# Runs a local script file on the EC2 instance using AWS SSM and waits for the result.
set -eu

SCRIPT=$(base64 -w0 "$1")

COMMAND_ID=$(aws ssm send-command \
  --instance-ids "$EC2_INSTANCE_ID" \
  --document-name AWS-RunShellScript \
  --parameters "commands=['echo $SCRIPT | base64 -d | bash']" \
  --query Command.CommandId --output text)

get() {
  aws ssm get-command-invocation --command-id "$COMMAND_ID" \
    --instance-id "$EC2_INSTANCE_ID" --query "$1" --output text
}

for _ in $(seq 1 60); do
  sleep 5
  STATUS=$(get Status 2>/dev/null || echo Pending)
  case "$STATUS" in
    Pending|InProgress|Delayed) continue ;;
  esac
  get StandardOutputContent
  get StandardErrorContent
  [ "$STATUS" = "Success" ] && exit 0
  echo "Remote command ended with status: $STATUS"
  exit 1
done

echo "Timed out waiting for EC2"
exit 1
