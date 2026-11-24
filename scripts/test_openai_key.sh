#!/bin/zsh
# Check that the OpenAI key works: list the models we can use, then send one tiny request
# (less than 100 tokens). The request is written in usage/openai_tokens.csv.
# The key is read from ~/.nca.env (OPENAI_API_KEY=...), which is outside the repository.
# Usage: scripts/test_openai_key.sh [model]      (default model: gpt-6-luna)

cd "$(dirname "$0")/.."
source ~/.nca.env
if [ -z "$OPENAI_API_KEY" ]; then
  echo "OPENAI_API_KEY missing in ~/.nca.env"
  exit 1
fi
MODEL=${1:-gpt-6-luna}

echo "== models we can use"
curl -s https://api.openai.com/v1/models -H "Authorization: Bearer $OPENAI_API_KEY" > /tmp/nca_models.json
python3 -c '
import json
data = json.load(open("/tmp/nca_models.json"))
if data.get("error"):
    print(data["error"])
else:
    for model in sorted(m["id"] for m in data["data"]):
        if "gpt" in model:
            print(model)'

echo "== tiny request to $MODEL"
curl -s https://api.openai.com/v1/responses \
  -H "Authorization: Bearer $OPENAI_API_KEY" -H "Content-Type: application/json" \
  -d "{\"model\": \"$MODEL\", \"input\": \"Reply with just: ok\", \"max_output_tokens\": 64}" \
  > /tmp/nca_reply.json

python3 - "$MODEL" <<'EOF'
import json, subprocess, sys
model = sys.argv[1]
data = json.load(open("/tmp/nca_reply.json"))
if data.get("error"):
    print(data["error"])
    sys.exit(1)

text = ""
for item in data.get("output", []):
    for part in item.get("content") or []:
        text += part.get("text", "")
usage = data["usage"]
cached = usage.get("input_tokens_details", {}).get("cached_tokens", 0)
print("status:", data["status"], "| reply:", repr(text), "| tokens:", usage["total_tokens"])

# write the request in the token ledger
subprocess.run(["python3", "scripts/log_usage.py", "--add", "test_openai_key", "openai/" + model,
                str(usage["input_tokens"]), str(cached), str(usage["output_tokens"])],
               stdout=subprocess.DEVNULL)
EOF

rm -f /tmp/nca_models.json /tmp/nca_reply.json
