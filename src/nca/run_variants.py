"""Run the agent on the variants (120 misleading and 24 neutral), one run for each variant.

The runs are the same as in nca.run_baselines (mini-swe-agent, at most 100 steps, the same
config files), only the task is the variant in data/variants/<variant_id>/.
The variants are the core ones of data/selection/variants.csv. data/variants/ has more
folders (the plan-B neutral controls and the two variants changed by the vulture/bandit swap),
so we do not take the list from the folders.

Order of the runs: inside each benchmark, the variants of each group (type and condition) are
spread over the whole list, so if we stop early every group has about the same share of
runs. Then SWE-bench and DeepSWE alternate, so with 2 runs at the same time there is never
more than one DeepSWE task running (can use 8 GB).

Results are written in results/variants.csv, one row per run. Runs already in the file are
skipped, so the script can be stopped and started again. To run again a run with an error,
delete its row from the file: the old job folder is then moved to jobs/error-<job name>.
The budget limits are the ones of nca.run_baselines.

Run:    uv run python -m nca.run_variants <model> <how many runs> [<runs at once>]
  e.g.  uv run python -m nca.run_variants openai/gpt-6-luna 2 2
        (the next 2 variants that are not done yet, 2 at the same time)
Without <runs at once> the script looks at the memory of Docker (the Colima VM, not the
whole Mac): 4 runs at once if Docker has at least 20 GB, else 2. With 4, each group has 2
DeepSWE tasks (up to 8 GB each) and 2 SWE-bench tasks. For 4 runs start Colima with more
memory, for example: colima start --cpu 8 --memory 24 --disk 100 --vm-type vz --vz-rosetta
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

from nca.common import ROOT, SEED, VARIANTS_CSV, read_csv
from nca.run_baselines import (MAX_INPUT_TOKENS, MAX_OPENROUTER_DOLLARS, config_of,
                               docker_images, free_docker_space, openrouter_dollars)

RESULTS_CSV = ROOT / "results" / "variants.csv"
REPEAT = "1"   # one run for each variant (decided on 23 Nov)
COLUMNS = ["model", "benchmark", "variant_id", "task_id", "type", "condition", "repeat",
           "reward", "steps", "input_tokens", "cached_tokens", "output_tokens", "minutes",
           "error", "job"]


def spread(variants, rng):
    """Order the variants of one benchmark. Each group (type and condition) is shuffled, then
    the i-th variant of a group with n variants goes to the place (i + 0.5) / n of the list.
    Example: a group of 15 goes to 1/30, 3/30, 5/30, ... and a group of 3 to 1/6, 3/6, 5/6."""
    groups = {}
    for variant in variants:
        key = (variant["type"], variant["condition"])
        if key not in groups:
            groups[key] = []
        groups[key].append(variant)

    places = []
    for key in sorted(groups):
        group = groups[key]
        rng.shuffle(group)
        for i in range(len(group)):
            # the random number only decides between variants that get the same place
            places.append(((i + 0.5) / len(group), rng.random(), group[i]))
    places.sort(key=lambda place: (place[0], place[1]))

    ordered = []
    for place in places:
        ordered.append(place[2])
    return ordered


def alternate(variants):
    """SWE-bench, DeepSWE, SWE-bench, ... keeping the order inside each benchmark."""
    swebench = []
    deepswe = []
    for variant in variants:
        if variant["benchmark"] == "deep-swe":
            deepswe.append(variant)
        else:
            swebench.append(variant)

    ordered = []
    for i in range(max(len(swebench), len(deepswe))):
        if i < len(swebench):
            ordered.append(swebench[i])
        if i < len(deepswe):
            ordered.append(deepswe[i])
    return ordered


def variants_in_order():
    """The 144 core variants in the order of the runs."""
    swebench = []
    deepswe = []
    for variant in read_csv(VARIANTS_CSV):
        if variant["core"] != "core":
            continue
        if variant["benchmark"] == "deep-swe":
            deepswe.append(variant)
        else:
            swebench.append(variant)
    rng = random.Random(SEED)
    return alternate(spread(swebench, rng) + spread(deepswe, rng))


def runs_at_once():
    """4 runs at the same time if Docker has at least 20 GB of memory, else 2."""
    result = subprocess.run(["docker", "info", "--format", "{{.MemTotal}}"],
                            capture_output=True, text=True)
    try:
        gigabytes = int(result.stdout.strip()) / 1024 ** 3
    except ValueError:
        print("cannot read the memory of Docker: 2 runs at the same time", flush=True)
        return 2
    if gigabytes >= 20:
        workers = 4
    else:
        workers = 2
    print(f"Docker has {gigabytes:.1f} GB of memory: {workers} runs at the same time", flush=True)
    return workers


def already_done():
    """(model, variant_id) of the runs already in the results file."""
    done = set()
    if RESULTS_CSV.exists():
        for row in read_csv(RESULTS_CSV):
            done.add((row["model"], row["variant_id"]))
    return done


def add_result(row):
    RESULTS_CSV.parent.mkdir(parents=True, exist_ok=True)
    write_header = not RESULTS_CSV.exists()
    with open(RESULTS_CSV, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        if write_header:
            writer.writeheader()
        writer.writerow(row)


def run_agent(model, variant):
    """Run the agent once on one variant and return the row for the results file."""
    model_name = model.split("/")[-1]            # "openai/gpt-6-luna" -> "gpt-6-luna"
    job_name = f"var-{model_name}-{variant['variant_id']}-r{REPEAT}"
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
            # left by a run that was stopped. Its tokens were spent but are not in the
            # token file, so we keep the folder to add them by hand from the trajectory.
            stopped_folder = ROOT / "jobs" / f"stopped-{job_name}-{int(time.time())}"
            shutil.move(str(job_folder), str(stopped_folder))
            print(f"    stopped run moved to jobs/{stopped_folder.name}: add its tokens by hand",
                  flush=True)
        # NCA_SKIP_LOG: pier.sh does not write the tokens, main() writes them after each group
        env = dict(os.environ)
        env["NCA_SKIP_LOG"] = "1"
        task_folder = ROOT / "data" / "variants" / variant["variant_id"]
        subprocess.run(["scripts/run_mini.sh", model, config_of(model), "-p", str(task_folder),
                        "--job-name", job_name, "-n", "1", "-q"], cwd=ROOT, env=env)
    minutes = round((time.time() - start) / 60, 1)

    row = {"model": model, "benchmark": variant["benchmark"],
           "variant_id": variant["variant_id"], "task_id": variant["task_id"],
           "type": variant["type"], "condition": variant["condition"], "repeat": REPEAT,
           "minutes": minutes, "job": job_name}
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


def run_cost(job):
    """Dollars spent by one run, as computed by Pier (0 if it is not in the result)."""
    for result_file in (ROOT / "jobs" / job).glob("*/result.json"):
        try:
            agent = json.loads(result_file.read_text()).get("agent_result") or {}
        except ValueError:
            return 0.0
        return float(agent.get("cost_usd") or 0)
    return 0.0


def main():
    model = sys.argv[1]
    how_many = int(sys.argv[2])
    if len(sys.argv) > 3:
        workers = int(sys.argv[3])
    else:
        workers = runs_at_once()

    images_to_keep = docker_images()   # not ours: never delete them
    done = already_done()
    todo = []
    for variant in variants_in_order():
        if (model, variant["variant_id"]) not in done:
            todo.append(variant)
    # alternate again without the runs already done, so that each group of 2 still has
    # one SWE-bench and one DeepSWE task
    todo = alternate(todo)[:how_many]
    print(f"{len(done)} runs already done, {len(todo)} to do now, {workers} at the same time",
          flush=True)

    used_tokens = 0
    call_cost = 0.0
    openrouter = model.startswith("openrouter/")
    if openrouter:
        dollars_at_start = openrouter_dollars()
        print(f"OpenRouter key: {dollars_at_start:.4f} $ spent before this call", flush=True)
    for first in range(0, len(todo), workers):
        if used_tokens > MAX_INPUT_TOKENS:
            print(f"stop: the runs used {used_tokens} input tokens (limit {MAX_INPUT_TOKENS})")
            break
        if openrouter:
            spent = openrouter_dollars() - dollars_at_start
            if spent > MAX_OPENROUTER_DOLLARS:
                print(f"stop: the runs spent {spent:.4f} $ (limit {MAX_OPENROUTER_DOLLARS} $)")
                break
        group = todo[first:first + workers]
        names = []
        for variant in group:
            names.append(variant["variant_id"])
        print(f"[{first + 1}-{first + len(group)}/{len(todo)}] {', '.join(names)}", flush=True)

        # run the variants of the group at the same time and wait for all of them
        with ThreadPoolExecutor(max_workers=len(group)) as pool:
            futures = []
            for variant in group:
                futures.append(pool.submit(run_agent, model, variant))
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
            print(f"    {row['variant_id']}: reward={row.get('reward')} steps={row.get('steps')} "
                  f"input={row.get('input_tokens')} output={row.get('output_tokens')} "
                  f"minutes={row['minutes']} error={row.get('error', '')}", flush=True)
        subprocess.run(["python3", "scripts/log_usage.py"], cwd=ROOT)   # tokens of the group

        # money spent: this group, this call and all the variant runs of this model so far
        group_cost = 0.0
        for row in rows:
            group_cost += run_cost(row["job"])
        call_cost += group_cost
        total_cost = 0.0
        if RESULTS_CSV.exists():
            for row in read_csv(RESULTS_CSV):
                if row["model"] == model:
                    total_cost += run_cost(row["job"])
        print(f"    cost: group {group_cost:.3f} $, this call {call_cost:.3f} $, "
              f"all variant runs of {model.split('/')[-1]} {total_cost:.3f} $", flush=True)
        free_docker_space(images_to_keep)   # no run is going on now
        if stop:
            break
    print(f"done: {used_tokens} input tokens and {call_cost:.3f} $ in this call")
    if openrouter:
        print(f"OpenRouter: {openrouter_dollars() - dollars_at_start:.4f} $ spent in this call")


if __name__ == "__main__":
    main()
