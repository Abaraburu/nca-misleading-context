#!/bin/zsh
# Wrapper around `pier run` with the settings every run needs:
#  - task images are linux/amd64 only (needed on Apple Silicon, harmless on x86)
#  - API keys come from ~/.nca.env, never from the repo
#  - tokens spent by API runs are appended to usage/ afterwards (scripts/log_usage.py)
#    (not when NCA_SKIP_LOG is set)
# Usage: scripts/pier.sh -p <task-or-dataset> --agent oracle --job-name <name> [pier run flags...]
# NOTE: any run with an openai/* or openrouter/* model spends budget; check with the team first.
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$HOME/.local/bin:$PATH"
export DOCKER_DEFAULT_PLATFORM=linux/amd64
rc=0
pier run --env docker --env-file ~/.nca.env "$@" || rc=$?
# nca.run_baselines sets NCA_SKIP_LOG and writes the tokens itself
if [ -z "${NCA_SKIP_LOG:-}" ]; then
  python3 scripts/log_usage.py
fi
exit $rc
