"""Choose the 60 tasks of the study: 30 from SWE-bench Verified and 30 Python tasks from DeepSWE.

The choice is random, with a fixed seed so that it can be repeated. A task can be chosen only if:
  - its reference solution modifies at least one existing Python file that is not a test
    (every distractor is placed next to code changed by the reference solution);
  - SWE-bench: it is not a psf__requests task (Pier cannot install the agent there, see docs/design.md);
  - DeepSWE: its language is Python;
  - the reference solution changes code inside at least one function or method
    (distractor types 1-3 need one).

How: we shuffle all candidate tasks with the seed and go through them in that order, keeping the
eligible ones until we have 30. This is the same as drawing 30 at random among the eligible tasks.
The SWE-bench tasks were drawn a second time with another seed, because one task of the first
draw always fails its tests even with the reference solution. We drew all 30 again instead of
replacing only that task, so that the sample stays a plain random draw (see main and
docs/design.md).

Output: data/selection/tasks.csv
Run:    uv run python -m nca.select_tasks
"""

import json
import random
import tomllib

from nca.common import RAW, SEED, TASKS_CSV, is_test_path, write_csv
from nca.targets import has_function_target, task_targets

TASKS_PER_BENCHMARK = 30
SWEBENCH_SEED = SEED + 1   # second draw of the SWE-bench tasks (see main)


def modified_files(patch):
    """Files modified by a git diff. Files created by the diff are not included."""
    files = []
    current_file = None
    is_new_file = False

    for line in patch.splitlines():
        if line.startswith("diff --git "):
            # a new file section starts: save the previous one
            if current_file is not None and not is_new_file:
                files.append(current_file)
            current_file = line.split(" b/")[-1]
            is_new_file = False
        elif line.startswith("new file mode") or line == "--- /dev/null":
            is_new_file = True

    if current_file is not None and not is_new_file:
        files.append(current_file)
    return files


def python_source_files(patch):
    """Modified files that are Python and not tests."""
    result = []
    for path in modified_files(patch):
        if path.endswith(".py") and not is_test_path(path):
            result.append(path)
    return result


def swebench_candidates():
    candidates = []
    for task_folder in sorted((RAW / "swe-bench-verified").iterdir()):
        config = json.loads((task_folder / "tests" / "config.json").read_text())
        if config["repo"] == "psf/requests":
            continue
        source_files = python_source_files(config["patch"])
        if not source_files:
            continue
        candidates.append({
            "benchmark": "swe-bench-verified",
            "task_id": task_folder.name,
            "repo": config["repo"],
            "base_commit": config["base_commit"],
            "category": config.get("difficulty", ""),
            "source_files": ";".join(source_files),
            "n_patch_files": len(modified_files(config["patch"])),
        })
    return candidates


def deepswe_candidates():
    candidates = []
    for toml_file in sorted((RAW / "deep-swe" / "tasks").glob("*/task.toml")):
        task_folder = toml_file.parent
        metadata = tomllib.loads(toml_file.read_text())["metadata"]
        if metadata.get("language") != "python":
            continue
        patch = (task_folder / "solution" / "solution.patch").read_text()
        source_files = python_source_files(patch)
        if not source_files:
            continue
        # "https://github.com/owner/name(.git)" -> "owner/name"
        repo = metadata["repository_url"].replace("https://github.com/", "")
        if repo.endswith(".git"):
            repo = repo[:-len(".git")]
        candidates.append({
            "benchmark": "deep-swe",
            "task_id": task_folder.name,
            "repo": repo,
            "base_commit": metadata["base_commit_hash"],
            "category": metadata.get("category", ""),
            "source_files": ";".join(source_files),
            "n_patch_files": len(modified_files(patch)),
        })
    return candidates


def choose(candidates, rng):
    """Shuffle the candidates and keep the first TASKS_PER_BENCHMARK that have a function target."""
    rng.shuffle(candidates)
    chosen = []
    skipped = []
    for task in candidates:
        if len(chosen) == TASKS_PER_BENCHMARK:
            break
        if has_function_target(task_targets(task)):
            chosen.append(task)
        else:
            skipped.append(task["task_id"])

    print(f"{candidates[0]['benchmark']}: {len(candidates)} candidates, "
          f"skipped (no function target): {skipped}")
    if len(chosen) < TASKS_PER_BENCHMARK:
        raise RuntimeError(f"only {len(chosen)} eligible tasks")
    chosen.sort(key=lambda task: task["task_id"])
    return chosen


def main():
    # First draw with SEED. The DeepSWE tasks of this draw are the ones we use.
    # The first SWE-bench draw is not used, but it must still be done before the DeepSWE one:
    # it moves the random generator forward, so the DeepSWE draw stays the same as before.
    rng = random.Random(SEED)
    first_swebench = choose(swebench_candidates(), rng)
    deepswe = choose(deepswe_candidates(), rng)

    # All 30 SWE-bench tasks are drawn again with SWEBENCH_SEED: in the first draw the oracle
    # check found a broken task (astropy__astropy-7606, see docs/design.md).
    print(f"first SWE-bench draw (not used): {len(first_swebench)} tasks")
    swebench = choose(swebench_candidates(), random.Random(SWEBENCH_SEED))

    rows = swebench + deepswe
    write_csv(TASKS_CSV, rows)
    print(f"wrote {len(rows)} tasks to {TASKS_CSV}")


if __name__ == "__main__":
    main()
