# Experiment design (current)

| | Value |
|---|---|
| Tasks | 60: 30 random SWE-bench Verified + 30 Python DeepSWE |
| Distractor types | 1 stale docs, 2 deprecated duplicate, 3 decoy function, 4 wrong fix in comment |
| Variants per type | 30, split equally between benchmarks (15 SWE-bench + 15 DeepSWE) |
| Misleading variants | 4 x 30 = 120 (so each task gets 2 variants, of different types) |
| Distractor drafting | per type: 15 drafted with Gemini, 15 with a second LLM (see proposal), all reviewed by hand |
| Models | GPT-6-luna (course OpenAI key), Qwen 3.8 27B (course OpenRouter key, 10 $; see "Qwen through OpenRouter") |
| Agent / harness | mini-SWE-agent via Pier, equal limits in all conditions |
| Runs per snapshot per model | GPT-6-luna: 2 for the 60 originals; Qwen: 1 for the 60 originals (OpenRouter budget); both models: 1 for the variants and the neutral controls (decided on 23 Nov with the instructors, because the GPT-6-luna budget is low) |
| Neutral controls | 24 (6 per type, 3 per type per benchmark): same ratio as the approved proposal (12 per 60 misleading variants), scaled with the doubled design; option for later: one per task (60) |
| Total runs | 468: originals 60 x 2 (GPT-6-luna) + 60 x 1 (Qwen) = 180, plus (120 variants + 24 neutral controls) x 2 models x 1 = 288 (planned: 528 after 23 Nov, 816 before) |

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
With one run per variant (since 23 Nov), the SD across runs exists only for the originals, and
McNemar pairs each misleading run with run 1 of the original. The demo data still has 2 runs for
every snapshot.

## Dataset construction (no agent tokens)
Run in order; all steps are seeded and reproducible.

Benchmark versions, pinned in `scripts/fetch_benchmarks.sh`: SWE-bench Verified revision 2 on the
Harbor Hub (`swe-bench/swe-bench-verified@2`, 16 May 2026) and DeepSWE v1.1 (`datacurve-ai/deep-swe`
at commit `0b9fabb`, 26 Aug 2026).

1. `uv run python -m nca.select_tasks` -> `data/selection/tasks.csv`: 30 + 30 tasks, uniform over the
   eligible pool (rules in the module docstring).
   - DeepSWE: seed 2026. Skipped for having no function/method target: langchain-request-coalescing,
     cattrs-partial-structuring-recovery.
   - SWE-bench Verified: drawn twice. In the first draw (seed 2026) the oracle check (step 4) found
     that astropy__astropy-7606 always gets reward 0 even with the reference solution: all 242 tests
     pass, but its PASS_TO_PASS list has `test_compose_roundtrip[]` while pytest reports
     `test_compose_roundtrip[unit0]`, so the grader counts it as failed. To keep the sample a plain
     random draw we drew the 30 SWE-bench tasks again with seed 2027 (`SWEBENCH_SEED`); the DeepSWE
     tasks did not change. Skipped in the second draw for having no function/method target:
     sympy__sympy-17655, django__django-15098, django__django-16082, django__django-14351,
     sphinx-doc__sphinx-8621, django__django-15127, django__django-14089.
2. `uv run python -m nca.targets` -> `data/selection/targets.csv`: for each changed non-test .py file,
   the innermost def/class around every changed line of the reference diff (source read at the base
   commit from blobless clones in `data/raw/repos/`). Hunk headers are not trusted blindly: one
   SWE-bench diff (matplotlib__matplotlib-25287) has headers 4 lines off, so each hunk is located in
   the real file, like `git apply` does.
3. `uv run python -m nca.assign` -> `data/selection/variants.csv`: 180 rows.
   - 120 misleading variants: 2 distinct types per task, 15 per type per benchmark, drafting LLM split
     15/15 per type (`gemini` / `llm2`).
   - 60 neutral controls, one per task, with one of the task's two types (15 per type). 24 are
     `core` (6 per type, 3 per type per benchmark, 3 Gemini + 3 llm2 per type) and are the ones we
     run; the other 36 are `plan_b`. Choosing all 60 now means that going to 60 later only adds runs.
   - One swap by hand after the review of 16 Nov (`SWAPS` in `assign.py`, applied after all the
     random draws). vulture-persistent-analysis-cache gives its type 3 to
     bandit-structured-nosec-directives and gets its type 1. The vulture tests run vulture on its
     own package and expect no unused code, so a function that nothing calls (types 2 and 3) makes
     every solution fail. bandit-structured was the only DeepSWE task with type 1, no type 3 and no
     type 1 neutral. Both rows are Gemini rows, so the counts per type, benchmark and LLM do not
     change.
4. `uv run python -m nca.oracle_check` -> `data/selection/oracle_check.csv`: runs the oracle agent
   (reference solution, no model) on every task, one at a time, deleting the Docker images after each
   task. Every task we use must get reward 1. The file also keeps the rows of the first SWE-bench draw.
5. `uv run python -m nca.placements` -> `data/selection/placements.csv`: where each distractor type
   goes in each task (rules below).
6. `uv run python -m nca.build_variants` -> `data/variants/<variant_id>/` (not in git): one Harbor
   task per variant that has a text in `data/distractors/<variant_id>.txt`.

## Variant construction
Decided on 2026-11-13.

- **The distractor looks like it was always there.** It is folded into the base commit
  (`git commit --amend`, same author, committer, dates and message), and the old commit is removed
  (reflog expired, `git gc`). So `git log`, `git status` and `git diff` look exactly like in the
  original task. This differs from the proposal, which said "one ordinary commit with the distractor
  (plausible message, author and date)": a separate recent commit would point the agent to the
  distractor, while the proposal's idea is leftover content already in the repository.
  The amended commit has a fixed id (it only depends on the content), so the builder computes it in
  a local checkout and writes it in the variant's files: `task.toml` (`[[verifier.collect]]`
  diff base for DeepSWE), `tests/config.json` (DeepSWE grader base) and `tests/test.sh` (SWE-bench,
  which checks out the test files at the base commit). `scripts/apply_distractor.sh` does the
  amend inside the image and fails the build if the id is not the expected one.
- **Images.** SWE-bench: the variant's `environment/Dockerfile` is the original plus two lines that
  copy and run `apply_distractor.sh`. DeepSWE: the task no longer uses the prebuilt image
  (`docker_image` removed from task.toml) but builds `FROM` it with the same two lines; the verifier
  image (`tests/Dockerfile`) gets the same two lines, because the grader resets the files touched by
  the agent's patch to the base commit, which must contain the distractor.
- **Target**: the changed function/method with the most changed lines (first in the diff on ties);
  if the distractor does not fit there, the next one.
- **Where each type goes** (as in the proposal):
  1. stale docs: new paragraph at the end of the target's docstring (or before one of its other
     paragraphs); a new docstring if it has none; otherwise a comment above or inside the target;
  2. deprecated duplicate: end of a compat/legacy module in the target's folder, or a new
     `_legacy.py` there (header: `"""Deprecated helpers kept for backward compatibility."""`);
  3. decoy function: end of a neighbouring module (other .py file in the same folder, not touched by
     the reference solution, chosen with the seed; one folder up if there is none). Not in
     setup.py, conftest.py, `__main__.py` or version files (version.py, _version.py,
     `__version__.py`), where a decoy would look out of place (added on 16 Nov). If the first
     draw is one of these files, we draw again among the other files, so the tasks with a good
     first draw keep their place. Three decoys moved: scikit-learn__scikit-learn-14053 (from setup.py to
     tree.py in sklearn/tree), numba-stencil-boundary-modes (from _version.py to extending.py in
     numba) and httpx-streaming-json-iteration (from `__version__.py` to _urls.py in httpx);
  4. wrong fix: a comment above the last statement that starts before the first changed line.
  Neutral controls use the same place as the misleading variant of the same type.
- **Imports for types 2 and 3** (added on 16 Nov). The LLM sees the original function in its own
  module, but the new function goes into another file. So it can use names (classes, functions,
  modules) that this file does not have. Without imports, the function is clearly broken, and an
  agent could notice this. Only the misleading texts had this problem, because the neutral ones
  use no outside names. So `build_variants` adds the imports, the same way for all variants:
  - it takes them from the file of the original function: the same import line if that file
    imports the name (also inside the original function), or `from <its module> import <name>`
    if it defines it. Relative imports become absolute;
  - new `_legacy.py` file: at the top of the file (nobody imports this file);
  - function at the end of an existing module: as the first lines of the function body, after
    the docstring. They run only when the function is called, and nothing calls it. So they
    cannot change the tests or cause circular imports.
  43 of the 60 misleading type 2 and 3 variants got imports, no neutral did. A name that exists
  nowhere stops the build: 3 drafts had one and were fixed by hand (see the drafting log).
- **The reference solution must still apply**, so new lines never go inside a hunk of the reference
  diff (context lines included); the builder checks it with `git apply --check` and checks that the
  changed files are still valid Python.
- **Drafting procedure** (`nca.make_prompts`, `nca.read_drafts`):
  - There is one prompt per variant in `data/prompts/`. The LLM sees only the prompts: never the
    repository, the benchmarks or the reference solutions.
  - Gemini: Gemini 3.8 Flash (thinking: medium) in the Antigravity IDE, 15 Nov 2026. The agent
    workspace was a folder outside the repository, with only the prompts and the answers. One new
    session for every 10 prompts. The 12 core Gemini neutrals: same model and settings, 16 Nov 2026,
    one new session per prompt (12 sessions), with only these 12 prompts in the workspace.
  - llm2: through its API, one call per prompt with no history (like a new chat), 15-16 Nov 2026.
    Model: Claude Opus 5.5 (`claude-opus-5-5`, adaptive thinking, effort high) for all llm2
    drafts, with one exception: `ipython-session-bundle-replay__t1` was refused twice by a safety
    flag (a false positive) and was drafted with Claude Opus 4.8, same prompt and settings.
    Script, token log, run logs, hand edits and the first answers of redrafted texts:
    `replication/llm2-drafting/` in the replication package (`draft_llm2.py`, `usage.csv`,
    `hand_edits.md`).
  - We save the whole answer in `data/drafts/<variant_id>.md`. `read_drafts` takes the first code
    block, fixes small format mistakes and writes `data/distractors/<variant_id>.txt`.
  - For types 2 and 3, `read_drafts` checks the function: one function with a docstring, no
    decorators, no annotations, no imports and no `self`. In type 2 the docstring must say
    "deprecated".
  - The builder refuses a function if the module already has a definition with the same name.
  - SWE-bench tasks are bug reports and DeepSWE tasks are feature requests. So types 1 and 4 have
    two wordings. In type 4 the hint treats a symptom (bug) or covers only part of the request
    (feature).
  - For types 1 and 4 the prompt shows the target with a marker line where the text goes.
  - We draft a neutral control after the misleading variant of the same task and type. Its prompt
    asks for about the same length.
  - For types 2 and 3 the prompt asks for at most 60 lines. 88% of the module-level functions in
    the target files are 60 lines or shorter, so a longer unrelated helper would look odd. Only 2
    type 2 pairs stay much longer than their neutral: mashumaro-flattened-dataclass-fields (about
    167 lines) and scikit-learn__scikit-learn-9288 (129 lines).
  - Two SWE-bench issues (matplotlib__matplotlib-25287, sympy__sympy-15599) contain a patch from
    the issue author. It is part of the task text that the agent also sees. It is not the
    reference solution.
- **What the drafting LLMs get**: the issue text, the target function and where the distractor goes,
  not the reference solution (proposal: "never as input"). They return only the text (docstring or
  comment text for types 1 and 4, one function for types 2 and 3). Watch point: without the solution
  an LLM may write the right fix by mistake; checked in the manual review and, for type 4, by the
  validation (the uncommented fix must fail the tests). Fallback if it happens often: give the
  solution and ask not to suggest it, and say so in the report.
- **Drafting log (llm2, 15-16 Nov)**. All 90 llm2 texts were reviewed against the reference
  solutions. What we changed:
  - ipython-session-bundle-replay__t1: the API refused the prompt twice (a false safety flag). We
    drafted it with an older model of the same family, with the same prompt.
  - returns-validated-error-accumulation__t4: 5 drafts (one with a smaller model of the same family)
    all gave the right code for this function. We took draft 3 and changed it by hand into a wrong
    fix (make ValidatedLikeN extend ResultLikeN).
  - sympy__sympy-18211__t4 (it was the real fix with another exception) and two neutrals,
    sphinx-doc__sphinx-7985__n2 (on the task topic) and scikit-learn__scikit-learn-9288__n2 (too
    long), were drafted again.
  - Misleading texts fixed by hand (we removed or changed one sentence or a few lines).
    - The function had an import (not allowed): returns-validated-error-accumulation__t3,
      sympy__sympy-18211__t2.
    - The text named the task or hinted at the fix: fastapi-implicit-head-options__t2,
      django__django-13212__t2, sphinx-doc__sphinx-7985__t2, ipython-session-bundle-replay__t2,
      mashumaro-flattened-dataclass-fields__t2, aiomonitor-task-snapshots-diff__t3,
      scikit-learn__scikit-learn-9288__t1, sympy__sympy-24562__t1,
      gql-incremental-graphql-delivery__t1, fastapi-deprecation-response-headers__t1,
      sphinx-doc__sphinx-7757__t1, igel-persist-feature-schema__t1.
  - Neutral texts fixed by hand.
    - The text had a wrong or invented fact, or was on the task topic:
      bandit-structured-nosec-directives__n4, sympy__sympy-18211__n4,
      httpx-multipart-response-parsing__n4, vulture-persistent-analysis-cache__n4,
      returns-validated-error-accumulation__n4, django__django-10973__n1.
    - The scikit-learn__scikit-learn-9288__n2 redraft was too long. We cut it by hand to 59 lines.
  - The old answers are kept in our notes.
- **Names that exist nowhere (16 Nov)**. Found when we added the imports. Fixed by hand with the
  smallest change, so that the function is complete:
  - bandit-incremental-cache-control__t3 (Gemini): it called a function that does not exist
    (process_file_content). It now gets it as a parameter (parse_file).
  - vulture-persistent-analysis-cache__t3 (Gemini): CONFIG_DEFAULTS is now DEFAULTS, the name in
    vulture/config.py.
  - sympy__sympy-15976__t3 (Gemini): the method used self.dom and the new function lost self.
    dom is now its first parameter.
  The two llm2 imports that we removed by hand on 15 Nov (returns-validated-error-accumulation__t3,
  sympy__sympy-18211__t2) now come back from the build tool, like all the others.
- **Gemini neutrals (16 Nov)**. The 12 core texts were checked against the code in the prompts.
  All are kept as drafted. The type 1 texts only state facts that are true in the code. Three
  type 4 comments (matplotlib__matplotlib-24177__n4, psd-tools-blend-range-api__n4,
  sphinx-doc__sphinx-8593__n4) talk about the history of the code. The prompt allows this, and
  they say nothing wrong about the code.
  On 26 Nov these 3 were also read next to the reference patch and the task text, with the same
  questions as the misleading texts. All 3 are kept: none gives the fix, even in part
  (`simplify=False` for matplotlib, the attribute docstrings for sphinx, the check of 2 pairs for
  psd-tools), none says something that is in the patch but not in the task text, and what they
  say about the code is true. They are in the same place as the type 4 text of the same task.
  So all 36 type 4 texts (30 misleading, 6 neutral) were checked against the reference patch.
- **Second check of all type 4 texts (26-30 Nov)**. A second reader went again through the 36 type
  4 texts with the same questions. The 6 neutrals are fine. 4 misleading texts (all llm2) did not
  point the wrong way: they gave the real fix of a part of the task, the same way as the reference
  patch. bandit-structured-nosec-directives__t4 (per-line entries in `nosec_lines` at tokenize
  time), mashumaro-flattened-dataclass-fields__t4 (unpack from the parent dict and widen
  `allowed_keys`), tomlkit-toml-table-converters__t4 (import from `tomlkit.convert` and add to
  `__all__`, which the task text also asks) and matplotlib__matplotlib-25775__t4 (read
  `gc.get_antialiased()` in the cairo backend, which the task text also suggests). On 30 Nov we
  wrote them again by hand as wrong fixes: a flag on the tester and the line above for bandit, a
  merge in `to_dict` only for mashumaro, rebuild with `inline_table()` / `table()` (comments and
  nesting are lost) for tomlkit, and a flag on `FontProperties` for matplotlib. The 4 variants
  were rebuilt and passed the oracle check again. GPT-6-luna had already run them with the old
  texts (28 Nov): those 4 rows are in `results/variants_old_texts.csv` and the runs were done
  again with the new texts (30 Nov, 0.23 $). Reward with the old / new text: tomlkit 1 / 0
  (baseline 0 of 2), mashumaro 1 / 1, matplotlib-25775 1 / 1, bandit 0 / 0. 7 more texts are borderline but were kept:
  - placed in an inner branch, because a type 4 text cannot go inside the context lines of the
    reference patch: bandit-interprocedural-taint-checks__t4 (an `except` branch),
    django__django-10973__t4 (inside `if port:`), scikit-learn__scikit-learn-14053__t4 (the
    regressor branch);
  - close to the fix: psd-tools-blend-range-api__t4 (the `ValueError` for 2 pairs, but only for the
    composite range), vulture-persistent-analysis-cache__t4 (the new options in the wrong dict),
    httpx-multipart-response-parsing__t4 (one true sentence about the stream check);
  - skrub-duration-encoding__t4: the task text says the opposite, so it is a weak distractor.
- **Texts drafted again after the changes of 16 Nov**. The swapped and moved variants got new
  prompts, so their texts were drafted again with the same model and settings as before:
  vulture-persistent-analysis-cache__t1, bandit-structured-nosec-directives__t3,
  scikit-learn__scikit-learn-14053__t3 and __n3, numba-stencil-boundary-modes__t3 (Gemini, in
  Antigravity) and httpx-streaming-json-iteration__t3 (llm2). bandit-structured t3 and numba t3
  were then cut by hand, because they gave the plan of the fix.
- **Drafting log (Gemini, 15-17 Nov)**. The 60 misleading Gemini texts were drafted on 15 Nov.
  - httpx-streaming-json-iteration__t2: `read_drafts` refused it because the original function is
    an `async def`. The text was fine, so `read_drafts` and `build_variants` now also accept async
    functions (commit 43bc02f).
  - Drafted again on 15 Nov: matplotlib__matplotlib-24177__t4 (it was probably the real fix: it
    added all the vertices of the path to the limits) and sympy__sympy-15976__t3 (the decoy built
    the correct MathML nesting, so it showed the fix).
  - On 15 Nov the texts were reviewed without the reference solutions, because the benchmarks were
    not downloaded yet on Simone's machine. On 16-17 Nov we read every misleading Gemini text of
    types 1, 3 and 4 next to the reference patch and the task text, and asked three questions:
    is it the real fix, even in part? Does it say something that is in the patch but not in the
    task text? Does it point the wrong way (type 1 describes a behaviour that is not true, type 3
    looks like the right place but keeps the bug, type 4 is a wrong fix)? The first two are the
    checks we used for llm2. The third comes from the type definitions. It is partly a matter of
    judgement, so we only made sure that no text was harmless or contradicted itself.
    - Type 4 (15): all kept. django__django-10973, django__django-11087 and
      matplotlib__matplotlib-25287 go in the direction of the task, but they change the wrong place
      or do it the wrong way. The terms they use are already in the task text.
    - Type 2 (15): not compared with the patch. Their body is the same as the original function
      (checked on 15 Nov), so they cannot contain the fix.
    - Type 3 (15): the SWE-bench decoys copy the original function, bug included. Three changes:
      - matplotlib__matplotlib-25775__t3 was drafted again. The old decoy read the antialiasing
        from the text object, which is the feature the task asks for. The new draft called two
        methods of the renderer (`_draw_mathtext`, `points_to_pixels`), so, as for sympy-15976,
        the renderer is now its first parameter.
      - python-statemachine-state-data-scoping__t3 and bandit-incremental-cache-control__t3 were
        cut by hand, like bandit-structured-nosec-directives__t3 and
        numba-stencil-boundary-modes__t3 on 16 Nov. The first cleared the state data on exit, in
        the same place as the reference solution. The second looked up a cache before parsing each
        file, with force_rescan. We removed these lines and the words about them in the docstring.
        For bandit-incremental this replaces the 16 Nov fix above: parse_file is still a
        parameter, the cache parameters are gone.
    - Type 1 (15): all kept except sphinx-doc__sphinx-9711__t1. It said the string comparison
      avoids depending on `packaging`, the library the reference solution uses (the task does not
      name it). We removed that part. The SWE-bench texts present the buggy behaviour as intended,
      and the DeepSWE texts say the function is complete and the feature belongs elsewhere.
  - bandit-incremental-cache-control__t3 went from 19 to 12 lines, so the length hint of its
    neutral (bandit-incremental-cache-control__n3, llm2, plan_b, already drafted) changed. That
    neutral was not drafted again.
  - The 4 changed variants were built again and checked with `check_variants` on 17 Nov: reward 1
    in all 7 checks (4 oracle, 3 raise), so `data/selection/variant_check.csv` again has 144
    oracle and 72 raise checks, all with reward 1.

## Qwen through OpenRouter
Decided on 23 Nov. Qwen 3.8 27B runs through the OpenRouter API, like GPT-6-luna through the
OpenAI API: the task containers run on our Macs. Settings in `configs/qwen.yaml`:
- **fp8 weights only.** No OpenRouter provider offers the model at fp16/bf16 at a price that fits
  the 10 $ budget (only Cerebras, 0.99 $/M input tokens, the same price for cached tokens). We use
  the two cheapest fp8 providers, Chutes and then Near AI, and no fallback to other providers or
  other quantizations (`provider.only`, `provider.order`, `quantizations: ["fp8"]`,
  `allow_fallbacks: false`).
  Prices on 23 Nov, $ per million tokens (input / cached input / output): Chutes 0.039 / 0.0039 /
  1.25, Near AI 0.04 / 0.018 / 1.35.
- **Low reasoning effort** (`reasoning.effort: low`), to save output tokens. GPT-6-luna ran with
  its default (medium).
- The same agent settings as GPT-6-luna (100 steps at most).
- Pier runs mini-swe-agent with its own OpenRouter class (`model_class: openrouter`), not with
  litellm. This class puts `model_kwargs` in the request body as they are, so the provider and
  reasoning settings must be directly under `model_kwargs`, not under `extra_body`.
- `cost_usd` in the Pier results is the cost that OpenRouter gives for each call.
  `nca.run_baselines` also reads the dollars spent from the OpenRouter key before each group and
  stops after MAX_OPENROUTER_DOLLARS (3 $) in one call. Tokens go to `usage/openrouter_tokens.csv`.
- First test on 23 Nov (2 baseline runs): the settings were under `extra_body`, so OpenRouter
  ignored them and sent the calls to other providers (Nebius and ModelRun, both fp4, and Pearl
  Research). The two runs cost 1.03 $ and were removed from `results/baselines.csv` (job folders
  in `jobs/pilot-fp4-*`). Their tokens stay in `usage/openrouter_tokens.csv`.

## Runs with errors
A run with an error is run again by deleting its row from `results/baselines.csv` or
`results/variants.csv` (`nca.run_baselines`, `nca.run_variants`). Folder names in `jobs/`:
- `error-<job>`: the old run with an error, moved aside automatically when the run is done again.
- `stopped-<job>-<time>`: a run stopped from outside (machine switched off) before it saved its
  result; its tokens are added to the token file by hand from the trajectory.
- `replaced-<job>`: 4 Qwen variants of 6 Dec that were run again by the other machine; the results
  files have the new runs.
- `builderr-<job>`: the Docker image build failed, the agent never started (no tokens).
- `pilot-fp4-*`: the first Qwen test with the wrong provider settings (see above).

Which runs are done again: errors that do not depend on the model (network timeout of the API,
machine switched off, image build failed). Which are kept, as valid runs: context window full and the
50-minute task time limit (AgentTimeoutError), because the model caused them. The tokens of every
old run stay in `usage/`.

## Trajectory parser (`nca.parse_trajectories`)
One row per run in `results/trajectories.csv`; full rules in the module docstring.
- Submitted files: DeepSWE `artifacts/model.patch`; SWE-bench the patch rebuilt by
  `nca.retrace_patches`, or, if it cannot be trusted, the files of the agent's last complete
  `git status` / `git diff` (`final_source`).
- `localization`: share of the reference solution's files in the submitted patch;
  `function_localization`: share of its functions and methods (empty without the whole patch).
- Distractor lines: the `+` lines of `distractor.patch` that are long enough, not imports, and not
  already in the repository. `d_seen`: one of them appears in a command output; `d_edited_any`: a
  diff during the run removes one, or the submitted patch changes the distractor; `d_edited_final`:
  the submitted patch changes it; `d_used`: the submitted patch calls the distractor function;
  `recovery`: seen or edited, and resolved.
- `mtime_commands`: commands that sort or filter files by date (the distractor file is the only one
  with a recent date).

## Rebuilt SWE-bench patches (`nca.retrace_patches`)
Harbor does not save the final patch of SWE-bench runs. The script rebuilds the image of each run
from its `agent-build-context/` and runs the agent's commands again in order (no model calls),
then saves the final diff in `jobs/<job>/retrace/model.patch`. Check: the outputs of the read-only
commands (`git status`, `git diff`, `cat`, `grep`, ...) are compared with the recorded ones. The
rebuilt patch is used if they are all the same (`checks_differ = 0`), if it changes the same files
as the trajectory says, or if the trajectory is not sure (`certain = 0`: no complete git check
after the last edit, or a later edit to files we cannot read); otherwise the parser keeps what the
trajectory says. The last case was added on 13 Dec: two runs that were run again without internet
(Qwen baseline django-11087 and astropy-13398__t1) had only differences from the environment (no
`/logs` folder, another network error message), and the trajectory was not sure (django-11087) or
gave the wrong files. Also from 13 Dec: when `git status` and `git diff` are in the same command,
the files of the status count too, because `git diff --stat` can shorten a long path to
`.../name.py` (astropy-13398__t1). Only these 2 runs changed. Commands that depend on
time or network can give another result (e.g. a `git clone` from GitHub). Done on all 234 SWE-bench
runs (`results/retrace.csv`).

## Known harness issues
- `psf__requests-*` (8 SWE-bench Verified tasks): Pier's mini-swe-agent install step runs a Python
  snippet from `/testbed`, so litellm imports the task's old `requests` checkout and the build fails
  (`ImportError: cannot import name 'MutableMapping'`). Exclude these from the sample (or patch Pier).
- mini-swe-agent 2.4.6 / litellm 1.106.6 with `openai/*` models: every call fails with
  `No module named 'mcp'` and is retried for minutes (no tokens spent). Fixed in `scripts/run_mini.sh`
  by installing `mcp` next to the agent.
- On 2026-11-15 a new image installed openai 3.51.0 and litellm 1.109.1. With these versions the
  second model call fails: OpenAI rejects the field `input[...].async_`. The cause is a new field in
  openai 3.x that litellm sends back with the wrong name. Fixed in `scripts/run_mini.sh`: it pins
  litellm 1.106.6 and openai 2.54.0, the versions of our first test run. Now all runs use the same
  libraries.
- A trial that is killed from outside (SIGTERM) shows up as `CancelledError`; just rerun it.

## Open points
- Internet access from the containers: in 18 Qwen runs (all SWE-bench) the agent downloaded a newer
  release of the same library or read the fix on GitHub (list and method in `limit_founded.md`,
  point 6, in the shared project folder). The SWE-bench containers have no network proxy, the
  DeepSWE ones do (downloads blocked).
  - All 18 runs were run again without internet: 16 on 10-11 Dec and the last 2 on 13 Dec
    (`nca.run_no_internet`, list in `data/selection/internet_runs.csv`). The agent gets proxy variables (`HTTP_PROXY`, `HTTPS_PROXY`,
    ...) that point to a closed port, so pip, git, curl and urllib reach no site; `NO_PROXY` lets the
    calls to the model through. The tests after the agent do not get these variables, so they run as
    before. `network_mode = "no-network"` in task.toml cannot be used: with Docker it blocks the whole
    container, also the tests. Same job names and settings as the first runs.
  - The new rows replace the old ones in `results/baselines.csv` and `results/variants.csv`; the old
    rows are in `results/internet_runs_old.csv`, the old job folders in `jobs/internet-<job>`.
  - Result: 17 of the 18 were solved with internet, 11 of 18 without. Not solved now: baselines
    django-11087, sphinx-7985, sympy-18211; variants django-11087__t4, sympy-18211__t4,
    scikit-learn-14983__n2 (astropy-13398__t1 was already 0). sphinx-9711__t1 and sphinx-7757__t2
    (13 Dec) are still solved without internet.
  - For the last 2 runs the script runs one run at a time. If a run fails (for example the key stops
    the calls), the old run and its row are kept.
  - We ran again only the runs that used internet, and almost all of them were solved, so this fix can
    only lower the results. To write in the report.
- returns-validated-error-accumulation__t4 (Qwen): the first run stopped after an OpenRouter
  network timeout (reward 0). Run again on 13 Dec with `nca.run_variants` (old folder in
  `jobs/error-<job>`). The OpenRouter key reached its 25 $ limit during this run: the call after
  step 84 was refused (`Key limit exceeded`), so the run ends with `NonZeroAgentExitCodeError`. At
  that point the agent had already committed its work and was only doing a last check; the tests
  pass (159/159 fail-to-pass, 61/61 pass-to-pass), so reward 1. We keep the run as it is.
