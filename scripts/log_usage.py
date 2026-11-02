"""Keep track of the OpenAI tokens used by the project, in usage/openai_tokens.csv.

The course key has a fixed budget and we cannot see its usage on the OpenAI website,
so every API call and every agent run is written in this file.

  python3 scripts/log_usage.py                     add the new Pier runs found in jobs/
  python3 scripts/log_usage.py --add SOURCE MODEL INPUT CACHED OUTPUT [NOTE]
                                                   add one row by hand
  python3 scripts/log_usage.py --summary           only print the totals
"""

import csv
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEDGER = ROOT / "usage" / "openai_tokens.csv"
COLUMNS = ["date", "source", "job", "trial", "task", "model",
           "input_tokens", "cached_tokens", "output_tokens", "total_tokens", "note"]


def read_ledger():
    if not LEDGER.exists():
        return []
    with open(LEDGER, newline="") as f:
        return list(csv.DictReader(f))


def add_rows(rows):
    write_header = not LEDGER.exists()
    LEDGER.parent.mkdir(exist_ok=True)
    with open(LEDGER, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        if write_header:
            writer.writeheader()
        writer.writerows(rows)


def make_row(date, source, model, input_tokens, cached_tokens, output_tokens,
             job="", trial="", task="", note=""):
    input_tokens = int(input_tokens or 0)
    cached_tokens = int(cached_tokens or 0)
    output_tokens = int(output_tokens or 0)
    return {"date": date, "source": source, "job": job, "trial": trial, "task": task,
            "model": model, "input_tokens": input_tokens, "cached_tokens": cached_tokens,
            "output_tokens": output_tokens, "total_tokens": input_tokens + output_tokens,
            "note": note}


def new_pier_runs():
    """One row for each Pier trial in jobs/ that used an OpenAI model and is not logged yet."""
    already_logged = set()
    for row in read_ledger():
        if row["trial"]:
            already_logged.add(row["trial"])

    rows = []
    for result_file in sorted((ROOT / "jobs").glob("*/*/result.json")):
        trial_folder = result_file.parent
        if trial_folder.name in already_logged:
            continue

        config = json.loads((trial_folder / "config.json").read_text())
        model = config.get("agent", {}).get("model_name") or ""
        if not model.startswith("openai/"):
            continue   # oracle runs and other models do not use the course key

        result = json.loads(result_file.read_text())
        agent = result.get("agent_result") or {}
        verifier = result.get("verifier_result") or {}
        reward = (verifier.get("rewards") or {}).get("reward")
        note = f"reward={reward}"
        if result.get("exception_info"):
            note += " exception=" + result["exception_info"]["exception_type"]

        rows.append(make_row(
            date=result.get("started_at", "")[:19],
            source="pier",
            model=model,
            input_tokens=agent.get("n_input_tokens"),
            cached_tokens=agent.get("n_cache_tokens"),
            output_tokens=agent.get("n_output_tokens"),
            job=trial_folder.parent.name,
            trial=trial_folder.name,
            task=result.get("task_name", ""),
            note=note,
        ))
    return rows


def print_summary():
    totals = {}   # model -> [number of rows, input, cached, output]
    for row in read_ledger():
        if row["model"] not in totals:
            totals[row["model"]] = [0, 0, 0, 0]
        totals[row["model"]][0] += 1
        totals[row["model"]][1] += int(row["input_tokens"])
        totals[row["model"]][2] += int(row["cached_tokens"])
        totals[row["model"]][3] += int(row["output_tokens"])

    print(f"{'model':<24}{'calls/runs':>11}{'input':>12}{'cached':>12}{'output':>10}")
    for model, (count, input_tokens, cached_tokens, output_tokens) in totals.items():
        print(f"{model:<24}{count:>11}{input_tokens:>12,}{cached_tokens:>12,}{output_tokens:>10,}")


def main():
    args = sys.argv[1:]
    if args and args[0] == "--add":
        source, model, input_tokens, cached_tokens, output_tokens = args[1:6]
        note = " ".join(args[6:])
        date = datetime.now().isoformat(timespec="seconds")
        add_rows([make_row(date, source, model, input_tokens, cached_tokens, output_tokens,
                           note=note)])
    elif args and args[0] == "--summary":
        pass
    else:
        rows = new_pier_runs()
        add_rows(rows)
        print(f"added {len(rows)} run(s) to {LEDGER}")
    print_summary()


if __name__ == "__main__":
    main()
