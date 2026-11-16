"""Run the agent on the original tasks (the baselines).

Each run uses mini-swe-agent with the settings of configs/baseline.yaml (at most 100 steps).
Several runs go at the same time, in groups. After each group the Docker images are deleted,
like in nca.oracle_check (careful: this deletes ALL Docker images of the machine).

The tasks are taken in a random order (with the seed), alternating SWE-bench and DeepSWE,
so a small batch has tasks of both benchmarks.
Results are written in results/baselines.csv, one row per run. Runs already in the file are
skipped, so the script can be stopped and started again. To run again a run with an error,
delete its row from the file: the old job folder is then moved to jobs/error-<job name>.

To protect the budget, the script stops when the runs of this call have used more than
MAX_INPUT_TOKENS input tokens.

Run:    uv run python -m nca.run_baselines <model> <repeat> <tasks per benchmark> <runs at once>
  e.g.  uv run python -m nca.run_baselines openai/gpt-6-luna 1 5 2
        (repeat 1 of 5 SWE-bench and 5 DeepSWE tasks, so 10 runs, 2 at the same time)
With 10 GB of memory for Docker, use 2 at the same time: a DeepSWE task can use 8 GB.
"""

import csv
import json
import os
import random
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

from nca.common import ROOT, SEED, TASKS_CSV, read_csv, task_folder

RESULTS_CSV = ROOT / "results" / "baselines.csv"
CONFIG = "configs/baseline.yaml"
MAX_INPUT_TOKENS = 150_000_000   # about 3-4 $ with the prices and cache we saw
COLUMNS = ["model", "benchmark", "task_id", "repeat", "reward", "steps", "input_tokens",
           "cached_tokens", "output_tokens", "minutes", "error", "job"]


def tasks_in_order():
    """All tasks in a random order (with the seed), alternating the two benchmarks."""
    swebench = []
    deepswe = []
    for task in read_csv(TASKS_CSV):
        if task["benchmark"] == "deep-swe":
            deepswe.append(task)
        else:
            swebench.append(task)
    random.Random(SEED).shuffle(swebench)
    random.Random(SEED).shuffle(deepswe)

    ordered = []
    for i in range(max(len(swebench), len(deepswe))):
        if i < len(swebench):
            ordered.append(swebench[i])
        if i < len(deepswe):
            ordered.append(deepswe[i])
    return ordered


def already_done():
    """(model, task_id, repeat) of the runs already in the results file."""
    done = set()
    if RESULTS_CSV.exists():
        for row in read_csv(RESULTS_CSV):
            done.add((row["model"], row["task_id"], row["repeat"]))
    return done


def add_result(row):
    RESULTS_CSV.parent.mkdir(parents=True, exist_ok=True)
    write_header = not RESULTS_CSV.exists()
    with open(RESULTS_CSV, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        if write_header:
            writer.writeheader()
        writer.writerow(row)


def run_agent(model, task, repeat):
    """Run the agent once on one task and return the row for the results file."""
    model_name = model.split("/")[-1]            # "openai/gpt-6-luna" -> "gpt-6-luna"
    job_name = f"base-{model_name}-{task['task_id']}-r{repeat}"
    job_folder = ROOT / "jobs" / job_name
    start = time.time()
    old_results = list(job_folder.glob("*/result.json"))
    if old_results and json.loads(old_results[0].read_text()).get("exception_info"):
        # an old run with an error (its row was deleted to run it again): keep it aside
        error_folder = ROOT / "jobs" / ("error-" + job_name)
        if error_folder.exists():
            shutil.rmtree(error_folder)
        shutil.move(str(job_folder), str(error_folder))
    if list(job_folder.glob("*/result.json")):
        # the run is finished but its row was not saved (the script was stopped):
        # read its result instead of spending the tokens again
        print("    reading the result of the finished run", flush=True)
    else:
        if job_folder.exists():
            shutil.rmtree(job_folder)   # left by a run that was stopped
        # NCA_SKIP_LOG: pier.sh does not write the tokens, because runs at the same time
        # could write the same row twice. main() writes them after each group.
        env = dict(os.environ)
        env["NCA_SKIP_LOG"] = "1"
        subprocess.run(["scripts/run_mini.sh", model, CONFIG, "-p", str(task_folder(task)),
                        "--job-name", job_name, "-n", "1", "-q"], cwd=ROOT, env=env)
    minutes = round((time.time() - start) / 60, 1)

    row = {"model": model, "benchmark": task["benchmark"], "task_id": task["task_id"],
           "repeat": repeat, "minutes": minutes, "job": job_name}
    result_files = list(job_folder.glob("*/result.json"))
    if not result_files:
        row["error"] = "no result.json"
        return row

    try:
        result = json.loads(result_files[0].read_text())
    except ValueError:
        row["error"] = "cannot read result.json"
        return row
    if result.get("exception_info"):
        row["error"] = result["exception_info"]["exception_type"]
    agent = result.get("agent_result") or {}
    row["steps"] = agent.get("n_agent_steps")
    row["input_tokens"] = agent.get("n_input_tokens")
    row["cached_tokens"] = agent.get("n_cache_tokens")
    row["output_tokens"] = agent.get("n_output_tokens")
    verifier = result.get("verifier_result") or {}
    rewards = verifier.get("rewards") or {}
    if rewards.get("reward") is not None:
        row["reward"] = float(rewards["reward"])    # always 0.0 or 1.0 in the file
    return row


def free_docker_space():
    """Delete all Docker images and build cache (the next task needs other images)."""
    subprocess.run(["docker", "image", "prune", "-a", "-f"], capture_output=True)
    subprocess.run(["docker", "builder", "prune", "-a", "-f"], capture_output=True)


def main():
    model = sys.argv[1]
    repeat = sys.argv[2]
    per_benchmark = int(sys.argv[3])
    workers = int(sys.argv[4])

    # the first tasks of each benchmark, in the order of tasks_in_order(),
    # without the runs that are already done
    done = already_done()
    todo = []
    count = {"swe-bench-verified": 0, "deep-swe": 0}
    for task in tasks_in_order():
        if count[task["benchmark"]] < per_benchmark:
            count[task["benchmark"]] += 1
            if (model, task["task_id"], repeat) not in done:
                todo.append(task)
    print(f"{len(todo)} runs to do, {workers} at the same time", flush=True)

    used_tokens = 0
    for first in range(0, len(todo), workers):
        if used_tokens > MAX_INPUT_TOKENS:
            print(f"stop: the runs used {used_tokens} input tokens (limit {MAX_INPUT_TOKENS})")
            break
        group = todo[first:first + workers]
        names = []
        for task in group:
            names.append(task["task_id"])
        print(f"[{first + 1}-{first + len(group)}/{len(todo)}] {', '.join(names)}", flush=True)

        # run the tasks of the group at the same time and wait for all of them
        with ThreadPoolExecutor(max_workers=len(group)) as pool:
            futures = []
            for task in group:
                futures.append(pool.submit(run_agent, model, task, repeat))
            rows = []
            for future in futures:
                rows.append(future.result())

        stop = False
        for row in rows:
            if row.get("error") == "no result.json":
                # pier did not even start the run (for example a problem with Docker or the
                # key): do not save the row, so the run is not marked as done
                print("stop: pier wrote no result. Check jobs/" + row["job"])
                stop = True
                continue
            add_result(row)
            used_tokens += int(row.get("input_tokens") or 0)
            print(f"    {row['task_id']}: reward={row.get('reward')} steps={row.get('steps')} "
                  f"input={row.get('input_tokens')} output={row.get('output_tokens')} "
                  f"minutes={row['minutes']} error={row.get('error', '')}", flush=True)
        subprocess.run(["python3", "scripts/log_usage.py"], cwd=ROOT)   # tokens of the group
        free_docker_space()     # no run is going on now, so all the images can be deleted
        if stop:
            break
    print(f"done: {used_tokens} input tokens in this call")


if __name__ == "__main__":
    main()
