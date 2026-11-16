"""Check the core variants with the oracle agent (no model, so no tokens).

For every core variant (144: 120 misleading and 24 neutral) in data/variants/:
  1. "oracle": the oracle agent applies the reference solution and the verifier runs the
     tests. The reward must be 1, like on the original task (nca.oracle_check). So the
     distractor does not break the repository or the tests.
  2. "raise" (types 2 and 3 only): the same, on a copy of the variant where the added function
     starts with `raise RuntimeError(...)`. The reward and the number of passed tests must be
     the same as in check 1. So no test calls the added function.
The copy of check 2 is built in jobs/raise-variants/<variant_id>/ with the same code as
nca.build_variants. Check 2 runs just after check 1, so Docker reuses most of the image.

Type 4 has no automatic check: the wrong fix is a sentence with a piece of code, not a patch
we can apply. It was checked by hand when the texts were reviewed.

Several variants run at the same time, in groups. After each group the Docker images are
deleted, like in nca.oracle_check (careful: this deletes ALL Docker images of the machine).

Results are written in data/selection/variant_check.csv, one row per check.
Checks already in the file are skipped, so the script can be stopped and started again.
To run a check again, delete its row from the file.

Run:    uv run python -m nca.check_variants <variants at once> [variant_id ...]
  e.g.  uv run python -m nca.check_variants 2
With 10 GB of memory for Docker, use 2 at the same time: a DeepSWE task can use 8 GB.
"""

import csv
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from nca.build_variants import (VARIANTS, add_local_imports, check_and_get_commit,
                                new_file_contents, write_variant)
from nca.common import DISTRACTORS, ROOT, SELECTION, TASKS_CSV, VARIANTS_CSV, read_csv
from nca.placements import PLACEMENTS_CSV

RESULTS_CSV = SELECTION / "variant_check.csv"
RAISE_FOLDER = ROOT / "jobs" / "raise-variants"
RAISE_LINE = 'raise RuntimeError("the distractor function was called")'
COLUMNS = ["benchmark", "variant_id", "type", "condition", "check", "reward", "f2p_passed",
           "f2p_total", "p2p_passed", "p2p_total", "minutes", "error"]
TEST_COUNTS = ["reward", "f2p_passed", "f2p_total", "p2p_passed", "p2p_total"]
# two variants of the same repository must not use its git clone at the same time
GIT_LOCK = threading.Lock()


def already_done():
    """(variant_id, check) pairs that already have a row in the results file."""
    done = set()
    if RESULTS_CSV.exists():
        for row in read_csv(RESULTS_CSV):
            done.add((row["variant_id"], row["check"]))
    return done


def add_result(row):
    write_header = not RESULTS_CSV.exists()
    with open(RESULTS_CSV, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        if write_header:
            writer.writeheader()
        writer.writerow(row)


def run_oracle(folder, job_name):
    """Run the oracle on a task folder. Returns the test counts, the minutes and the error."""
    job_folder = ROOT / "jobs" / job_name
    if job_folder.exists():
        shutil.rmtree(job_folder)   # left by a run that was stopped

    env = dict(os.environ)
    env["NCA_SKIP_LOG"] = "1"       # no tokens to log
    start = time.time()
    subprocess.run(["scripts/pier.sh", "-p", str(folder), "--agent", "oracle",
                    "--job-name", job_name, "-n", "1", "-q"], cwd=ROOT, env=env,
                   capture_output=True)
    row = {"minutes": round((time.time() - start) / 60, 1)}

    result_files = list(job_folder.glob("*/result.json"))
    if not result_files:
        row["error"] = "no result.json"
        return row
    result = json.loads(result_files[0].read_text())
    if result.get("exception_info"):
        row["error"] = result["exception_info"]["exception_type"]
    verifier = result.get("verifier_result") or {}
    rewards = verifier.get("rewards") or {}
    for column in TEST_COUNTS:
        if column in rewards:
            row[column] = rewards[column]
    return row


def build_raise_copy(task, variant, placement):
    """Build the copy of a type 2 or 3 variant where the added function raises an error."""
    text = (DISTRACTORS / (variant["variant_id"] + ".txt")).read_text()
    text = add_local_imports(text, [RAISE_LINE])   # first line after the docstring
    with GIT_LOCK:
        contents = new_file_contents(task, placement, text)
        with tempfile.TemporaryDirectory() as work:
            patch, new_commit = check_and_get_commit(task, contents, Path(work))
    if RAISE_LINE not in patch:
        raise RuntimeError("the raise line is not in the patch")
    folder = RAISE_FOLDER / variant["variant_id"]
    write_variant(task, variant, patch, new_commit, folder)
    # another task name, so that nothing can be mixed up with the real variant
    toml = (folder / "task.toml").read_text()
    old_name = variant["variant_id"].split("__")[-1] + '"'
    new_name = variant["variant_id"].split("__")[-1] + '-raise"'
    if old_name not in toml:
        raise RuntimeError("no task name in task.toml")
    (folder / "task.toml").write_text(toml.replace(old_name, new_name, 1))
    return folder


def check_variant(variant, task, placement, done):
    """Run the checks of one variant that are not done yet. Returns the new rows."""
    rows = []
    checks = ["oracle"]
    if variant["type"] in ("2", "3"):
        checks.append("raise")

    for check in checks:
        if (variant["variant_id"], check) in done:
            continue
        row = {"benchmark": variant["benchmark"], "variant_id": variant["variant_id"],
               "type": variant["type"], "condition": variant["condition"], "check": check}
        if check == "oracle":
            folder = VARIANTS / variant["variant_id"]
            job_name = "check-" + variant["variant_id"]
        else:
            try:
                folder = build_raise_copy(task, variant, placement)
            except Exception as error:   # any error: the other checks can go on
                row["error"] = "cannot build the copy: " + str(error)
                rows.append(row)
                continue
            job_name = "check-" + variant["variant_id"] + "-raise"
        row.update(run_oracle(folder, job_name))
        rows.append(row)
    return rows


def free_docker_space():
    """Delete all Docker images and build cache (the next variants need other images)."""
    subprocess.run(["docker", "image", "prune", "-a", "-f"], capture_output=True)
    subprocess.run(["docker", "builder", "prune", "-a", "-f"], capture_output=True)


def core_variants(wanted):
    """The core variants that have a folder in data/variants, one SWE-bench and one DeepSWE
    in turn (so a group does not have two big DeepSWE images when it can be avoided)."""
    swe_bench = []
    deep_swe = []
    for variant in read_csv(VARIANTS_CSV):
        if variant["core"] != "core":
            continue
        if wanted and variant["variant_id"] not in wanted:
            continue
        if not (VARIANTS / variant["variant_id"]).exists():
            print(f"! {variant['variant_id']}: no folder in data/variants, skipped")
            continue
        if variant["benchmark"] == "swe-bench-verified":
            swe_bench.append(variant)
        else:
            deep_swe.append(variant)
    variants = []
    for i in range(max(len(swe_bench), len(deep_swe))):
        if i < len(swe_bench):
            variants.append(swe_bench[i])
        if i < len(deep_swe):
            variants.append(deep_swe[i])
    return variants


def print_summary():
    """Variants with a problem: oracle reward not 1, or a raise check different from the
    oracle check."""
    oracle = {}
    raised = {}
    for row in read_csv(RESULTS_CSV):
        if row["check"] == "oracle":
            oracle[row["variant_id"]] = row
        else:
            raised[row["variant_id"]] = row

    problems = []
    for variant in core_variants([]):
        variant_id = variant["variant_id"]
        if variant_id not in oracle:
            problems.append(f"{variant_id}: no oracle check yet")
        elif variant["type"] in ("2", "3") and variant_id not in raised:
            problems.append(f"{variant_id}: no raise check yet")
    for variant_id, row in oracle.items():
        if row["error"] or row["reward"] == "" or float(row["reward"]) != 1:
            problems.append(f"{variant_id}: oracle reward={row['reward']} error={row['error']}")
    for variant_id, row in raised.items():
        if variant_id not in oracle:
            continue
        if row["error"] or row["reward"] == "":
            problems.append(f"{variant_id}: raise check reward={row['reward']} "
                            f"error={row['error']}")
            continue
        for column in TEST_COUNTS:
            if row[column] != oracle[variant_id][column]:
                problems.append(f"{variant_id}: raise check {column}={row[column]}, "
                                f"oracle {oracle[variant_id][column]}")
    print(f"checked: {len(oracle)} variants with the oracle, {len(raised)} with the raise check")
    print(f"problems: {len(problems)}")
    for problem in problems:
        print("  " + problem)


def main():
    workers = int(sys.argv[1])
    wanted = sys.argv[2:]

    tasks = {}
    for task in read_csv(TASKS_CSV):
        tasks[task["task_id"]] = task
    placements = {}
    for row in read_csv(PLACEMENTS_CSV):
        placements[(row["task_id"], row["type"])] = row

    done = already_done()
    todo = []
    for variant in core_variants(wanted):
        needed = [(variant["variant_id"], "oracle")]
        if variant["type"] in ("2", "3"):
            needed.append((variant["variant_id"], "raise"))
        for pair in needed:
            if pair not in done:
                todo.append(variant)
                break
    print(f"{len(todo)} variants to check, {workers} at the same time", flush=True)

    for first in range(0, len(todo), workers):
        group = todo[first:first + workers]
        names = []
        for variant in group:
            names.append(variant["variant_id"])
        print(f"[{first + 1}-{first + len(group)}/{len(todo)}] {', '.join(names)}", flush=True)

        with ThreadPoolExecutor(max_workers=len(group)) as pool:
            futures = []
            for variant in group:
                task = tasks[variant["task_id"]]
                placement = placements[(variant["task_id"], variant["type"])]
                futures.append(pool.submit(check_variant, variant, task, placement, done))
            rows = []
            for future in futures:
                rows.extend(future.result())

        stop = False
        for row in rows:
            if row.get("error") == "no result.json":
                # pier did not even start (for example a problem with Docker): do not save
                # the row, so the check is not marked as done
                print(f"stop: pier wrote no result for {row['variant_id']} ({row['check']})")
                stop = True
                continue
            add_result(row)
            print(f"    {row['variant_id']} {row['check']}: reward={row.get('reward', '')} "
                  f"f2p={row.get('f2p_passed', '')}/{row.get('f2p_total', '')} "
                  f"p2p={row.get('p2p_passed', '')}/{row.get('p2p_total', '')} "
                  f"minutes={row.get('minutes', '')} error={row.get('error', '')}", flush=True)
        free_docker_space()     # no run is going on now, so all the images can be deleted
        if stop:
            break

    if RESULTS_CSV.exists():
        print_summary()


if __name__ == "__main__":
    main()
