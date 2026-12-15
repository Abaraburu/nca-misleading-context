# Robustness of Coding Agents to Misleading Repository Context

Neural Code Analysis 2026 (USI), Lorenzo Agliati and Simone Casati.
We add realistic misleading artifacts (stale docs, deprecated duplicates, decoy functions,
wrong fixes in comments) to SWE-bench Verified and DeepSWE tasks and measure how much they
hurt mini-SWE-agent. Current numbers (tasks, variants, models, runs): [docs/design.md](docs/design.md).

## Replication

The code, the task sample, the prompts, the distractor texts, the result tables and the token logs
are in this repository. Three things are not in git:
- the benchmark task files: `scripts/fetch_benchmarks.sh` downloads them into `data/raw/`;
- the variant folders: `nca.build_variants` writes them into `data/variants/`;
- the trajectories of the runs (the `jobs/` folder, about 1.2 GB, 185 MB as a zip): they are too
  large for git, so they are attached to the release
  [v1.0](https://github.com/Abaraburu/nca-misleading-context/releases/tag/v1.0) as
  `nca-trajectories.zip`. In the trajectories the API keys are replaced with `REDACTED`.

There are three levels. Level 1 and 2 need no API keys.

### 1. The numbers of the report (only uv, no Docker)

```bash
uv sync
uv run python -m nca.analysis results/total_runs.csv
```

This prints pass@1, the GEE and mixed-model odds ratios, the results per distractor type (with
Holm correction), localization and McNemar. It takes a few seconds.

### 2. The result tables from the trajectories (no Docker)

The parser reads the files of each task repository at the task's base commit, so it needs the
benchmark task files and a clone of each task repository.

```bash
# the runs, in jobs/
curl -L -O https://github.com/Abaraburu/nca-misleading-context/releases/download/v1.0/nca-trajectories.zip
unzip nca-trajectories.zip
# the benchmark task files, in data/raw/ (Harbor is only used to download SWE-bench Verified)
uv tool install harbor==0.25.0
./scripts/fetch_benchmarks.sh
# blobless clones of the task repositories, in data/raw/repos/
uv run python -c "from nca.common import read_csv, TASKS_CSV; from nca.targets import repo_folder; [repo_folder(t['repo']) for t in read_csv(TASKS_CSV)]"
# the tables and the analysis
uv run python -m nca.parse_trajectories   # writes results/trajectories.csv
uv run python -m nca.merge_csv_result     # writes results/total_runs.csv
uv run python -m nca.analysis results/total_runs.csv
```

We checked this on a clean copy on 13 Dec 2026: `results/trajectories.csv`,
`results/total_runs.csv` and the analysis output were the same, byte for byte.

Harbor does not save the final patch of SWE-bench runs. `nca.retrace_patches` runs the commands
of the agent again in the task's Docker image (no model calls) and saves the patch in
`jobs/<job>/retrace/`. The rebuilt patches are already in the zip. To run it again (needs
Docker), delete the rows you want from `results/retrace.csv` and run
`uv run python -m nca.retrace_patches [job ...]`.

### 3. The variants and the runs (Docker, and API keys for the runs)

Setup is in the next sections. These steps also need the task files and the clones of level 2.
The variants come from the files in `data/` with fixed seeds, in this order (details in [docs/design.md](docs/design.md), "Dataset construction" and "Variant
construction"):

```bash
uv run python -m nca.select_tasks     # data/selection/tasks.csv (60 tasks)
uv run python -m nca.targets          # data/selection/targets.csv
uv run python -m nca.assign           # data/selection/variants.csv
# oracle_check deletes ALL Docker images and the build cache: do not run it on a machine
# that uses Docker for other work
uv run python -m nca.oracle_check     # data/selection/oracle_check.csv (Docker, no model)
uv run python -m nca.placements       # data/selection/placements.csv
uv run python -m nca.build_variants   # data/variants/ (one Harbor task per variant)
uv run python -m nca.check_variants   # oracle and "raise" checks of the variants (Docker, no model)
```

The distractor texts started as LLM drafts that we edited and checked by hand: the prompts are in
`data/prompts/`, the answers in `data/drafts/` and the final texts in `data/distractors/`. The
models are not deterministic, so we keep the texts we used and do not draft them again.

The runs spend API budget. The run scripts are `nca.run_baselines`, `nca.run_variants` and
`nca.run_no_internet`; the docstring at the top of each script says how to run it. Every call is
logged in `usage/`. New runs will not give exactly the same results, because the models are not
deterministic. The versions we used are in "Environment of our runs" below.

### Folders in `jobs/` (in the zip)

| Folder | Count | What it is |
|---|---|---|
| `base-<model>-<task>-r<n>` | 180 | runs on the original tasks (gpt-6-luna: 2 runs per task, Qwen: 1 run per task) |
| `var-<model>-<variant>-r1` | 288 | runs on the variants (144 per model) |
| `internet-<job>` | 18 | old Qwen runs where the agent downloaded code from the internet, replaced by runs without internet (list in `data/selection/internet_runs.csv`) |
| `error-<job>` | 6 | old runs with an error, run again |
| `stopped-<job>-<time>` | 1 | a run stopped before the end (machine switched off), run again |
| `replaced-<job>` | 4 | Qwen variants from 6 Dec, run again on the other machine |
| `builderr-<job>` | 1 | the Docker image build failed, the agent never started |
| `oracle-<task>` | 90 | oracle agent (no model, `nca.oracle_check`) on 88 tasks (the 60 used and 28 checked but not used) and on 2 variants |
| `check-<variant>` | 216 | oracle checks of the variants (`nca.check_variants`): 144 normal and 72 "raise" checks |

The results tables use only the `base-*` and `var-*` folders. Each run folder has `result.json`
(reward, errors) and one trial folder with `agent/` (trajectory of mini-SWE-agent) and
`verifier/` (test results). SWE-bench runs also have `retrace/` next to `result.json`.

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

## Environment of our runs

All runs (15 Nov - 11 Dec 2026) ran on two Apple Silicon Macs, with these versions:

| | Version |
|---|---|
| macOS | 27.2.1 |
| Colima | 0.10.3 (`--vm-type vz --vz-rosetta`) |
| Docker | engine 29.5.2; client 29.9.2 (Mac 1) and 29.9.3 (Mac 2) |
| Pier / Harbor | 0.3.1 / 0.25.0 |
| mini-swe-agent | 2.4.6, with `mcp==2.3.0`, `litellm==1.106.6`, `openai==2.54.0` (`scripts/run_mini.sh`) |
| Python (analysis) | 3.12 (`.python-version`), packages in `uv.lock` |
| Benchmarks | SWE-bench Verified revision 2, DeepSWE v1.1 at commit `0b9fabb` (`scripts/fetch_benchmarks.sh`) |

Colima and Docker were installed on 2 Nov and not updated during the runs.
The task images are public and pulled by tag. Their digests, recorded on 10 Dec 2026, are in
`results/image_digests.csv` (`python3 scripts/record_image_digests.py`): all 60 were pushed or built
before the first run, so they are the images the runs used.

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
- `data/selection/` task sample, targets, variants, placements and checks; `data/prompts/`,
  `data/drafts/`, `data/distractors/` the distractor texts
- `results/` result tables (`total_runs.csv` is the input of the analysis); `usage/` token logs
- `jobs/` Pier outputs (git-ignored, in `nca-trajectories.zip` of the release v1.0)
