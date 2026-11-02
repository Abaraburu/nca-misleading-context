# Experiment design (current)

Source of truth: the updated proposal of 2026-11-02
(`OneDrive/NCA Project/Project Proposal - Misleading Context.pdf`). The version approved on
2026-10-27 is kept in the mail attachments; the changes below override it.

| | Value |
|---|---|
| Tasks | 60: 30 random SWE-bench Verified + 30 Python DeepSWE |
| Distractor types | 1 stale docs, 2 deprecated duplicate, 3 decoy function, 4 wrong fix in comment |
| Variants per type | 30, split equally between benchmarks (15 SWE-bench + 15 DeepSWE) |
| Misleading variants | 4 x 30 = 120 (so each task gets 2 variants, of different types) |
| Distractor drafting | per type: 15 drafted with Gemini, 15 with a second LLM (see proposal), all reviewed by hand |
| Neutral controls | same format/size/position, unrelated content; count to confirm (12 in the old text) |
| Models | GPT-6-luna (course OpenAI key), Qwen 3.8 27B |
| Agent / harness | mini-SWE-agent via Pier, equal limits in all conditions |
| Runs per snapshot per model | 2 |
| Total runs | (60 originals + 120 variants + N controls) x 2 models x 2 = 720 + 4N (768 with N = 12) |

## Statistical analysis (`src/nca/analysis.py`)
Follows the course's guidance for binary outcomes with repeated runs (Lecture 8): the task is the
experimental unit and all its snapshots and runs are correlated, so observations are clustered by task.
This replaces McNemar as the primary test of the proposal, which is kept as a complementary check.

| Question | Outcome | Method |
|---|---|---|
| Descriptive | resolved | pass@1 per model x condition, mean and SD across the runs |
| RQ1 impact (primary) | resolved | logistic GEE clustered by task, exchangeable correlation; condition (original = reference, misleading, neutral) + model + benchmark; odds ratios with 95% CI, pooled, per model, per benchmark |
| RQ1 robustness | resolved | mixed-effects logistic regression, random intercepts for task and repository, fixed condition + model + benchmark (statsmodels, variational Bayes) |
| RQ1 extra content vs misleading | resolved | neutral controls as a level of `condition` in the same models |
| RQ1 localization | share of reference files/functions edited | GEE, Gaussian family |
| RQ2 distractor type | resolved | GEE with type as factor (original = reference), Holm-corrected p-values (exploratory) |
| Complementary | resolved | McNemar on paired (original, misleading) runs per model |
| RQ3 behaviour | opened / edited distractor, recovery | descriptive + manual review of up to 10 trajectories |

`uv run python -m nca.analysis --demo` runs everything on synthetic data with known effects.

## Dataset construction (no agent tokens)
Run in order; all steps are seeded (2026) and reproducible.

1. `uv run python -m nca.select_tasks` -> `data/selection/tasks.csv`: 30 + 30 tasks, uniform over the
   eligible pool (rules in the module docstring). Skipped for having no function/method target:
   django__django-13569, langchain-request-coalescing, cattrs-partial-structuring-recovery.
2. `uv run python -m nca.targets` -> `data/selection/targets.csv`: for each changed non-test .py file,
   the innermost def/class around every changed line of the reference diff (source read at the base
   commit from blobless clones in `data/raw/repos/`).
3. `uv run python -m nca.assign` -> `data/selection/variants.csv`: 120 variants, 2 distinct types per
   task, 15 per type per benchmark, drafting LLM split 15/15 per type (`gemini` / `llm2`).

Note for building variants: DeepSWE's verifier collects the agent's work with
`git diff <base_commit> HEAD`, so the distractor commit must also become the new diff base
(`[[verifier.collect]]` in task.toml), and it must be added to the separate verifier image
(`tests/Dockerfile`) too.

## Known harness issues
- `psf__requests-*` (8 SWE-bench Verified tasks): Pier's mini-swe-agent install step runs a Python
  snippet from `/testbed`, so litellm imports the task's old `requests` checkout and the build fails
  (`ImportError: cannot import name 'MutableMapping'`). Exclude these from the sample (or patch Pier).
- mini-swe-agent 2.4.6 / litellm 1.106.6 with `openai/*` models: every call fails with
  `No module named 'mcp'` and is retried for minutes (no tokens spent). Fixed in `scripts/run_mini.sh`
  by installing `mcp` next to the agent.
- A trial that is killed from outside (SIGTERM) shows up as `CancelledError`; just rerun it.

## Open points in the updated text
The new sentences were added to the Setup paragraph, but older numbers elsewhere were not updated:
- Distractor types still says "Each task gets one variant ... (15 tasks per type, 60 variants in total)".
- The neutral-control sentence is truncated ("We also add a neutral control to which has ...").
- Analysis still says "the 12 neutral controls" and "15 tasks per type".
- Schedule still says "72 core variants (60 misleading, 12 neutral)" and "792 core runs".
