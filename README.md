# Robustness of Coding Agents to Misleading Repository Context

Neural Code Analysis 2026 (USI), Lorenzo Agliati and Simone Casati.
We add realistic misleading artifacts (stale docs, deprecated duplicates, decoy functions,
wrong fixes in comments) to SWE-bench Verified and DeepSWE tasks and measure how much they
hurt mini-SWE-agent. Current numbers (tasks, variants, models, runs): [docs/design.md](docs/design.md).

## Setup

Requirements: [uv](https://docs.astral.sh/uv/), git, Docker. Task images are **linux/amd64 only**
(SWE-bench: `swebench/sweb.eval.x86_64.*`, DeepSWE: `public.ecr.aws/d3j8x8q7/swe-bench-202605:*`,
about 800 MB each), so full runs need an x86 machine; on Apple Silicon they run under emulation.

```bash
uv tool install datacurve-pier==0.3.1   # Pier, the DeepSWE harness (Harbor fork)
uv tool install harbor==0.25.0          # Harbor, only used to download SWE-bench Verified
uv sync                                 # analysis environment
./scripts/fetch_benchmarks.sh           # task definitions into data/raw/ (no images)
```

API key: put `OPENAI_API_KEY=...` in `~/.nca.env` (outside the repo), then check it with
`./scripts/test_openai_key.sh`. Every call spends the course budget, and the OpenAI dashboard does
not show it to us: every call and run is recorded in `usage/openai_tokens.csv`
(`python3 scripts/log_usage.py --summary` prints the totals). `scripts/pier.sh` and
`scripts/test_openai_key.sh` update it automatically; anything else must be added with `--add`.

mini-swe-agent runs go through `scripts/run_mini.sh <model> <agent-config> ...`, which pins the agent
version and installs a missing dependency (see docs/design.md, Known harness issues).

Docker on macOS (Apple Silicon), via Colima with Rosetta:

```bash
brew install colima docker docker-compose docker-buildx
colima start --cpu 6 --memory 10 --disk 100 --vm-type vz --vz-rosetta
```

`docker-compose` and `docker-buildx` are CLI plugins: `~/.docker/config.json` needs
`"cliPluginsExtraDirs": ["/opt/homebrew/lib/docker/cli-plugins"]`.

## Running

Always go through `scripts/pier.sh`: it forces `DOCKER_DEFAULT_PLATFORM=linux/amd64` (without it the
image build fails on ARM with "no match for platform in manifest") and loads `~/.nca.env`.

```bash
# no API tokens: applies the reference solution, checks the verifier (reward 1.0 expected)
./scripts/pier.sh -p data/raw/swe-bench-verified/psf__requests-1142 --agent oracle --job-name smoke-oracle
```

By default Pier deletes the task image after each trial (`--delete`); add `--no-delete` to keep it
when running the same task several times.

## Layout

- `data/raw/` downloaded benchmarks (git-ignored): `deep-swe/tasks/` (117 tasks, 34 Python,
  pinned commit), `swe-bench-verified/` (500 tasks)
- `scripts/` setup and run scripts
- `src/nca/` variant generation, trajectory parsing, analysis
- `jobs/` Pier outputs (git-ignored)
