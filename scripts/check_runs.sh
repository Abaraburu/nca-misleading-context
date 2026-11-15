#!/bin/zsh
# Look for problems of the machine (not of the agent) in the agent runs.
#  1. Out of memory: the kernel of the Docker VM (Colima) writes a line every time it kills a
#     process because memory is full. The log starts when the VM starts.
#  2. Commands killed (exit code 137, usually memory) or stopped by the agent's command time
#     limit (slow machine), in the logs of the agent.
# Usage: scripts/check_runs.sh [job name pattern]     (default: base-*)
cd "$(dirname "$0")/.."
PATTERN=${1:-base-*}

echo "== Processes killed for lack of memory in the Docker VM"
lines=$(colima ssh -- sudo dmesg -T | grep -i -E "out of memory|oom-kill|killed process")
if [ -z "$lines" ]; then
  echo "none"
else
  echo "$lines"
fi

echo
echo "== Runs with killed commands (exit code 137)"
found=0
for log in jobs/${~PATTERN}/*/agent/mini-swe-agent.txt; do
  if grep -q -E "<returncode>137</returncode>|returncode.: 137|^Killed" "$log"; then
    echo "$log"
    found=1
  fi
done
if [ $found -eq 0 ]; then
  echo "none"
fi

echo
echo "== Runs with commands stopped by the time limit (number of commands)"
found=0
for log in jobs/${~PATTERN}/*/agent/mini-swe-agent.txt; do
  n=$(grep -c "timed out after" "$log")
  if [ "$n" -gt 0 ]; then
    echo "$n  $log"
    found=1
  fi
done
if [ $found -eq 0 ]; then
  echo "none"
fi
