"""Check that the 60 selected tasks work in our setup, using the oracle agent.

The oracle agent does not use a model: it applies the official solution and then the
verifier runs the tests. If everything works the reward is 1. A task with reward 0 or
with an error cannot be used as it is (our runs would fail because of the setup, not
because of the agent).

The tasks run one at a time. After each task the Docker images are deleted, because
every task has its own image of 3-5 GB and 60 of them do not fit on the disk.
Careful: this deletes ALL Docker images and build cache of the machine, so do not run it
on a machine that uses Docker for other work.

Results are written in data/selection/oracle_check.csv, one row per task.
The script can be stopped and started again: tasks already in the file are skipped.
To run a task again (for example after an error), delete its row from the file.

  uv run python -m nca.oracle_check
"""

import csv
import json
import shutil
import subprocess
import time

from nca.common import ROOT, SELECTION, TASKS_CSV, read_csv, task_folder

RESULTS_CSV = SELECTION / "oracle_check.csv"
COLUMNS = ["benchmark", "task_id", "reward", "f2p_passed", "f2p_total",
           "p2p_passed", "p2p_total", "minutes", "error"]


def already_checked():
    """Task ids that already have a row in the results file."""
    done = set()
    if RESULTS_CSV.exists():
        for row in read_csv(RESULTS_CSV):
            done.add(row["task_id"])
    return done


def add_result(row):
    write_header = not RESULTS_CSV.exists()
    with open(RESULTS_CSV, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        if write_header:
            writer.writeheader()
        writer.writerow(row)


def run_oracle(task):
    """Run the oracle on one task and return the row for the results file."""
    job_name = "oracle-" + task["task_id"]
    job_folder = ROOT / "jobs" / job_name
    if job_folder.exists():
        shutil.rmtree(job_folder)   # left by a run that was stopped

    start = time.time()
    subprocess.run(["scripts/pier.sh", "-p", str(task_folder(task)), "--agent", "oracle",
                    "--job-name", job_name, "-n", "1", "-q"], cwd=ROOT)
    minutes = round((time.time() - start) / 60, 1)

    row = {"benchmark": task["benchmark"], "task_id": task["task_id"], "minutes": minutes}
    result_files = list(job_folder.glob("*/result.json"))
    if not result_files:
        row["error"] = "no result.json"
        return row

    result = json.loads(result_files[0].read_text())
    if result.get("exception_info"):
        row["error"] = result["exception_info"]["exception_type"]

    verifier = result.get("verifier_result") or {}
    rewards = verifier.get("rewards") or {}
    for column in ["reward", "f2p_passed", "f2p_total", "p2p_passed", "p2p_total"]:
        if column in rewards:
            row[column] = rewards[column]
    return row


def free_docker_space():
    """Delete all Docker images and build cache (the next task needs other images)."""
    subprocess.run(["docker", "image", "prune", "-a", "-f"], capture_output=True)
    subprocess.run(["docker", "builder", "prune", "-a", "-f"], capture_output=True)


def main():
    tasks = read_csv(TASKS_CSV)
    done = already_checked()

    for number, task in enumerate(tasks, start=1):
        if task["task_id"] in done:
            continue
        print(f"[{number}/{len(tasks)}] {task['task_id']}", flush=True)
        row = run_oracle(task)
        add_result(row)
        print(f"    reward={row.get('reward', '')} minutes={row['minutes']} "
              f"error={row.get('error', '')}", flush=True)
        free_docker_space()

    # final count, only for the tasks we use now
    # (the file also keeps the rows of the first SWE-bench draw)
    current_ids = set()
    for task in tasks:
        current_ids.add(task["task_id"])
    checked = 0
    passed = 0
    for row in read_csv(RESULTS_CSV):
        if row["task_id"] in current_ids:
            checked += 1
            if row["reward"] in ("1", "1.0"):
                passed += 1
    print(f"done: {passed}/{checked} tasks with reward 1")


if __name__ == "__main__":
    main()
