#!/bin/zsh
# Run mini-swe-agent through scripts/pier.sh with the agent settings shared by all our runs.
# Usage: scripts/run_mini.sh <model> <agent-config.yaml> -p <task-or-dataset> --job-name <name> [pier flags...]
#   e.g. scripts/run_mini.sh openai/gpt-6-luna configs/smoke.yaml -p data/raw/swe-bench-verified/pallets__flask-5014 --job-name smoke
# NOTE: openai/* and openrouter/* models spend budget; check with the team first.
#  - version pinned so every run uses the same agent
#  - mcp: litellm's Responses API path imports it but mini-swe-agent does not install it
#    (without it every model call fails with "No module named 'mcp'")
#  - litellm and openai are pinned to the versions of our first test run (2 Nov 2026).
#    With openai 3.x, litellm sends a field "async_" in the history,
#    and the API rejects the second call.
set -euo pipefail
MODEL=$1
CONFIG=$2
shift 2   # the other arguments are passed to pier as they are

"$(dirname "$0")/pier.sh" --agent mini-swe-agent --model "$MODEL" \
  --ak version=2.4.6 \
  --ak 'extra_python_packages=["mcp==2.3.0", "litellm==1.106.6", "openai==2.54.0"]' \
  --ak "config_file=$CONFIG" \
  "$@"
