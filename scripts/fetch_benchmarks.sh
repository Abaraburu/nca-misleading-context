#!/bin/zsh
# Download the two benchmarks (task definitions only, no Docker images) into data/raw/.
# Re-runnable: existing downloads are skipped.
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$HOME/.local/bin:$PATH"

DEEPSWE_COMMIT=0b9fabb   # datacurve-ai/deep-swe, v1.1 tasks (2026-08-26)
SWEBENCH_REVISION=2      # Harbor Hub swe-bench/swe-bench-verified, revision 2 (2026-05-16)
mkdir -p data/raw

if [ ! -d data/raw/deep-swe ]; then
  git clone -q https://github.com/datacurve-ai/deep-swe data/raw/deep-swe
  git -C data/raw/deep-swe checkout -q "$DEEPSWE_COMMIT"
fi
echo "DeepSWE: $(ls data/raw/deep-swe/tasks | wc -l | tr -d ' ') tasks @ $(git -C data/raw/deep-swe rev-parse --short HEAD)"

if [ ! -d data/raw/swe-bench-verified ]; then
  harbor download "swe-bench/swe-bench-verified@$SWEBENCH_REVISION" -o data/raw
fi
echo "SWE-bench Verified: $(ls data/raw/swe-bench-verified | wc -l | tr -d ' ') tasks @ revision $SWEBENCH_REVISION"
