"""Put the runs of results/baselines.csv and results/variants.csv in one table for nca.analysis.

One row per run, with the columns that nca.analysis reads:
  benchmark, repo, task_id, snapshot, condition, dtype, model, run, resolved
  - snapshot: the task for the original runs, the variant for the others
  - dtype: the distractor type (type_name in data/selection/variants.csv) for misleading runs,
    empty otherwise
  - localization, function_localization: from results/trajectories.csv (written by
    nca.parse_trajectories), if it exists. Every run must be in it (run the parser again after new
    runs); they are empty for a run whose submitted files or patch we cannot know (nca.analysis
    leaves those runs out).
results/variants_old_texts.csv (the 4 type 4 runs with the old texts) is not used.

Every row is checked against data/selection (task, benchmark, variant, type, condition).
Nothing is written if a row does not match, a run appears twice, a reward is not 0 or 1, or a
model given on the command line has no runs. Runs with an error but with a reward are kept
(e.g. Qwen over its context limit: the tests ran on the code written up to there).

Run:    uv run python -m nca.merge_csv_result [model ...]
  e.g.  uv run python -m nca.merge_csv_result openai/gpt-6-luna
        (only the runs of gpt-6-luna; with no model, all the runs)
then:   uv run python -m nca.analysis results/total_runs.csv
(run uv run python -m nca.parse_trajectories first, to have the localization columns)
"""

import sys

from nca.common import ROOT, TASKS_CSV, VARIANTS_CSV, read_csv, write_csv

BASELINES_CSV = ROOT / "results" / "baselines.csv"
VARIANT_RUNS_CSV = ROOT / "results" / "variants.csv"
OUTPUT_CSV = ROOT / "results" / "total_runs.csv"
TRAJECTORIES_CSV = ROOT / "results" / "trajectories.csv"
CONDITIONS = ["original", "misleading", "neutral"]


def check_run(run, where, seen, key, problems):
    """Checks shared by baseline and variant runs. Returns resolved (0 or 1), or None."""
    if key in seen:
        problems.append(f"{where}: this run appears twice")
    seen.add(key)

    if not run["repeat"].isdigit():
        problems.append(f"{where}: repeat is {run['repeat']!r}, not a number")

    try:
        reward = float(run["reward"])
    except ValueError:
        reward = None
    if reward not in (0.0, 1.0):
        problems.append(f"{where}: reward is {run['reward']!r}, not 0 or 1")
        return None
    return int(reward)


def baseline_rows(models, tasks, problems):
    rows = []
    seen = set()
    for number, run in enumerate(read_csv(BASELINES_CSV), start=1):
        if models and run["model"] not in models:
            continue
        where = f"baselines.csv row {number} ({run['model']}, {run['task_id']})"

        task = tasks.get(run["task_id"])
        if task is None:
            problems.append(f"{where}: task not in tasks.csv")
            continue
        if run["benchmark"] != task["benchmark"]:
            problems.append(f"{where}: benchmark {run['benchmark']}, tasks.csv says {task['benchmark']}")

        key = (run["model"], run["task_id"], run["repeat"])
        resolved = check_run(run, where, seen, key, problems)
        rows.append({"benchmark": task["benchmark"], "repo": task["repo"], "task_id": task["task_id"],
                     "snapshot": task["task_id"], "condition": "original", "dtype": "",
                     "model": run["model"], "run": run["repeat"], "resolved": resolved})
    return rows


def variant_rows(models, tasks, variants, problems):
    rows = []
    seen = set()
    for number, run in enumerate(read_csv(VARIANT_RUNS_CSV), start=1):
        if models and run["model"] not in models:
            continue
        where = f"variants.csv row {number} ({run['model']}, {run['variant_id']})"

        variant = variants.get(run["variant_id"])
        if variant is None or variant["core"] != "core":
            problems.append(f"{where}: not a core variant of data/selection/variants.csv")
            continue
        for column in ("benchmark", "task_id", "type", "condition"):
            if run[column] != variant[column]:
                problems.append(f"{where}: {column} {run[column]}, data/selection says {variant[column]}")
        task = tasks[variant["task_id"]]

        if variant["condition"] == "misleading":
            dtype = variant["type_name"]
        else:
            dtype = ""

        key = (run["model"], run["variant_id"], run["repeat"])
        resolved = check_run(run, where, seen, key, problems)
        rows.append({"benchmark": task["benchmark"], "repo": task["repo"], "task_id": task["task_id"],
                     "snapshot": variant["variant_id"], "condition": variant["condition"],
                     "dtype": dtype, "model": run["model"], "run": run["repeat"],
                     "resolved": resolved})
    return rows


def add_localization(rows, problems):
    """Copy the localization columns of each run from results/trajectories.csv."""
    parsed = {(r["model"], r["snapshot"], r["run"]): r for r in read_csv(TRAJECTORIES_CSV)}
    for row in rows:
        key = (row["model"], row["snapshot"], row["run"])
        if key not in parsed:
            problems.append(f"{key} is not in trajectories.csv: run python -m nca.parse_trajectories again")
        else:
            row["localization"] = parsed[key]["localization"]
            row["function_localization"] = parsed[key]["function_localization"]


def print_coverage(rows, tasks, variants):
    """Runs and resolved runs for each model and condition, and how much of the plan is done."""
    planned = {"original": len(tasks), "misleading": 0, "neutral": 0}
    for variant in variants.values():
        if variant["core"] == "core":
            planned[variant["condition"]] += 1

    for model in sorted({row["model"] for row in rows}):
        print(model)
        for condition in CONDITIONS:
            runs = [row for row in rows if row["model"] == model and row["condition"] == condition]
            done = len({row["snapshot"] for row in runs})
            resolved = sum(row["resolved"] for row in runs)
            if condition == "original":
                unit = "tasks"
            else:
                unit = "variants"
            line = f"  {condition:<10} {len(runs):>4} runs, {done:>3}/{planned[condition]} {unit:<8}"
            if runs:
                line += f" resolved {resolved}/{len(runs)} ({resolved / len(runs):.3f})"
            if done < planned[condition]:
                line += "  INCOMPLETE"
            print(line)


def main():
    models = sys.argv[1:]
    tasks = {task["task_id"]: task for task in read_csv(TASKS_CSV)}
    variants = {variant["variant_id"]: variant for variant in read_csv(VARIANTS_CSV)}

    problems = []
    rows = baseline_rows(models, tasks, problems) + variant_rows(models, tasks, variants, problems)
    for model in models:
        if not any(row["model"] == model for row in rows):
            problems.append(f"no runs of {model} (models are written as in the results, "
                            "e.g. openai/gpt-6-luna)")
    if not rows:
        problems.append("no runs to write")
    elif TRAJECTORIES_CSV.exists():
        add_localization(rows, problems)

    if problems:
        print(f"{len(problems)} problem(s), {OUTPUT_CSV.name} not written:")
        for problem in problems:
            print("  " + problem)
        sys.exit(1)

    write_csv(OUTPUT_CSV, rows)
    print(f"wrote {len(rows)} runs to {OUTPUT_CSV}")
    for column in ("localization", "function_localization"):
        if column in rows[0]:
            missing = sum(1 for row in rows if row[column] == "")
            print(f"{column} from {TRAJECTORIES_CSV.name}: {len(rows) - missing} runs, {missing} without "
                  "(submitted files or patch not known)")
    print_coverage(rows, tasks, variants)


if __name__ == "__main__":
    main()
