"""Run again, without internet, the Qwen runs that took code from the internet.

In the SWE-bench tasks the container had internet (allow_internet = true in task.toml).
In some runs Qwen used it to download a newer version of the same library, clone the
project from GitHub or read the issue or pull request: code that may already contain the fix.
These runs are listed in data/selection/internet_runs.csv.

How internet is blocked: the agent gets proxy variables (HTTP_PROXY, HTTPS_PROXY, ...) that
point to a closed port, so pip, git, curl and urllib cannot reach any site. NO_PROXY lets the
calls to the model (openrouter.ai) through. The tests after the agent do not get these
variables, so they run as in the first runs (they need the network for pip and uv).
We cannot use network_mode = "no-network" in task.toml: with Docker it blocks the whole
container, also for the tests.

For each run the script:
  1. moves the old job folder to jobs/internet-<job name> (kept, not deleted),
  2. runs the agent again with the same job name and the same settings (configs/qwen.yaml),
  3. writes the old row in results/internet_runs_old.csv and puts the new row in its place
     in results/baselines.csv or results/variants.csv,
  4. warns if the trajectory shows a download that worked.
Runs already in results/internet_runs_old.csv are skipped, so the script can be started again.
It stops when the OpenRouter key passes MAX_KEY_DOLLARS (now above the 25 $ limit of the key:
the key itself stops the calls, and a run that fails keeps the old run and its row).

Run:    uv run python -m nca.run_no_internet
"""

import csv
import json
import os
import shutil
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

from nca.common import ROOT, read_csv
from nca.run_baselines import docker_images, free_docker_space, openrouter_dollars

MODEL = "openrouter/qwen/qwen3.8-27b"
RUNS_CSV = ROOT / "data" / "selection" / "internet_runs.csv"
OLD_ROWS_CSV = ROOT / "results" / "internet_runs_old.csv"
MAX_KEY_DOLLARS = 30.0   # the key has a limit of 25 $: here we let the key itself stop the runs
WORKERS = 1              # one at a time: if the key stops a run, we lose only that one
# columns of OLD_ROWS_CSV: the baseline columns, then the ones only in the variants
OLD_COLUMNS = ["file", "model", "benchmark", "task_id", "repeat", "reward", "steps",
               "input_tokens", "cached_tokens", "output_tokens", "minutes", "error", "job",
               "variant_id", "type", "condition"]
CLOSED_PORT = "http://127.0.0.1:9"
NO_INTERNET = []
for name in ["HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy"]:
    NO_INTERNET += ["--ae", f"{name}={CLOSED_PORT}"]
NO_INTERNET += ["--ae", "NO_PROXY=openrouter.ai", "--ae", "no_proxy=openrouter.ai"]
# words that show a download that worked (pip, git clone)
DOWNLOAD_WORKED = ["Successfully downloaded", "Saved ./", "Saved /tmp", "Receiving objects"]


def task_folder(run):
    if run["kind"] == "variant":
        return ROOT / "data" / "variants" / run["id"]
    return ROOT / "data" / "raw" / "swe-bench-verified" / run["id"]


def results_file(run):
    if run["kind"] == "baseline":
        return ROOT / "results" / "baselines.csv"
    return ROOT / "results" / "variants.csv"


def old_row(run):
    for row in read_csv(results_file(run)):
        if row["job"] == run["job"]:
            return row
    raise ValueError("no row for " + run["job"])


def minutes_of(result):
    """Minutes of the whole trial, from the times written by pier."""
    start = datetime.fromisoformat(result["started_at"].replace("Z", "+00:00"))
    end = datetime.fromisoformat(result["finished_at"].replace("Z", "+00:00"))
    return round((end - start).total_seconds() / 60, 1)


def download_worked(job_folder):
    """True if the agent's output shows a download that worked."""
    for path in job_folder.glob("*/agent/mini-swe-agent.trajectory.json"):
        text = path.read_text()
        for words in DOWNLOAD_WORKED:
            if words in text:
                return True
    return False


def run_agent(run):
    """Run the agent again on one task without internet and return the new row."""
    job_folder = ROOT / "jobs" / run["job"]
    internet_folder = ROOT / "jobs" / ("internet-" + run["job"])
    if job_folder.exists():
        if internet_folder.exists():
            shutil.rmtree(job_folder)   # a new run that was stopped: not useful
        else:
            shutil.move(str(job_folder), str(internet_folder))
    env = dict(os.environ)
    env["NCA_SKIP_LOG"] = "1"     # the tokens are written after each group
    subprocess.run(["scripts/run_mini.sh", MODEL, "configs/qwen.yaml", "-p", str(task_folder(run)),
                    "--job-name", run["job"], "-n", "1", "-q"] + NO_INTERNET, cwd=ROOT, env=env)

    row = dict(old_row(run))
    for key in ["reward", "steps", "input_tokens", "cached_tokens", "output_tokens", "minutes",
                "error"]:
        row[key] = ""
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
    row["minutes"] = minutes_of(result)
    rewards = (result.get("verifier_result") or {}).get("rewards") or {}
    if rewards.get("reward") is not None:
        row["reward"] = float(rewards["reward"])
    return row


def keep_old_run(run):
    """The new run failed: move it aside and put the old run back in its place."""
    job_folder = ROOT / "jobs" / run["job"]
    internet_folder = ROOT / "jobs" / ("internet-" + run["job"])
    if not internet_folder.exists():
        print("    WARNING: no old folder jobs/" + internet_folder.name, flush=True)
        return
    if job_folder.exists():
        stopped_folder = ROOT / "jobs" / f"stopped-{run['job']}-{int(time.time())}"
        shutil.move(str(job_folder), str(stopped_folder))
    shutil.move(str(internet_folder), str(job_folder))


def replace_row(run, new_row):
    """Keep the old row in OLD_ROWS_CSV and put the new row in the results file."""
    path = results_file(run)
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        columns = reader.fieldnames
        rows = list(reader)
    old = None
    for i, row in enumerate(rows):
        if row["job"] == run["job"]:
            old = row
            rows[i] = {key: new_row.get(key, "") for key in columns}
    # one file for the old rows of both results files: the columns of both, empty if missing
    write_header = not OLD_ROWS_CSV.exists()
    with open(OLD_ROWS_CSV, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=OLD_COLUMNS, restval="")
        if write_header:
            writer.writeheader()
        writer.writerow({"file": path.name, **old})
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def main():
    done = set()
    if OLD_ROWS_CSV.exists():
        for row in read_csv(OLD_ROWS_CSV):
            done.add(row["job"])
    todo = []
    for run in read_csv(RUNS_CSV):
        if run["job"] not in done:
            todo.append(run)
    print(f"{len(todo)} runs to do without internet, {WORKERS} at the same time", flush=True)

    images_to_keep = docker_images()   # not ours: never delete them
    for first in range(0, len(todo), WORKERS):
        dollars = openrouter_dollars()
        print(f"OpenRouter key: {dollars:.4f} $", flush=True)
        if dollars > MAX_KEY_DOLLARS:
            print(f"stop: the key passed {MAX_KEY_DOLLARS} $")
            break
        group = todo[first:first + WORKERS]
        names = []
        for run in group:
            names.append(run["id"])
        print(f"[{first + 1}-{first + len(group)}/{len(todo)}] {', '.join(names)}", flush=True)
        with ThreadPoolExecutor(max_workers=len(group)) as pool:
            rows = list(pool.map(run_agent, group))
        stop = False
        for run, row in zip(group, rows):
            if row.get("error") == "no result.json":
                print("stop: pier wrote no result. Check jobs/stopped-..., old run kept")
                keep_old_run(run)
                stop = True
                continue
            failed = row.get("error") and row["error"] != "AgentTimeoutError"
            if failed or row.get("reward") in ("", None) or not row.get("steps"):
                # for example the key stopped the calls: keep the old run and its row
                print(f"    {run['id']}: error {row.get('error')} reward {row.get('reward')} "
                      f"steps {row.get('steps')}, old run kept", flush=True)
                keep_old_run(run)
                stop = True
                continue
            replace_row(run, row)
            print(f"    {run['id']}: reward={row.get('reward')} steps={row.get('steps')} "
                  f"minutes={row.get('minutes')} error={row.get('error', '')}", flush=True)
            if download_worked(ROOT / "jobs" / run["job"]):
                print("    WARNING: a download worked in this run, check the trajectory", flush=True)
                stop = True
        subprocess.run(["python3", "scripts/log_usage.py"], cwd=ROOT)   # tokens of the group
        free_docker_space(images_to_keep)
        if stop:
            break
    print(f"OpenRouter key at the end: {openrouter_dollars():.4f} $")


if __name__ == "__main__":
    main()
