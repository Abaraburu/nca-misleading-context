"""Keep track of the tokens used by the project.

The course OpenAI key has a fixed budget and we cannot see its usage on the OpenAI website,
so every API call and every agent run is written in usage/openai_tokens.csv.
The runs with OpenRouter models (Qwen) are written in usage/openrouter_tokens.csv. The money
spent on OpenRouter is shown by the OpenRouter key itself (nca.run_baselines prints it).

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
# one file for each API: the start of the model name -> file
LEDGERS = {"openai/": ROOT / "usage" / "openai_tokens.csv",
           "openrouter/": ROOT / "usage" / "openrouter_tokens.csv"}
COLUMNS = ["date", "source", "job", "trial", "task", "model",
           "input_tokens", "cached_tokens", "output_tokens", "total_tokens", "note"]


def ledger_of(model):
    """The file of a model ("openai/gpt-6-luna" -> usage/openai_tokens.csv)."""
    for start, ledger in LEDGERS.items():
        if model.startswith(start):
            return ledger
    return None


def read_ledger(ledger):
    if not ledger.exists():
        return []
    with open(ledger, newline="") as f:
        return list(csv.DictReader(f))


def add_rows(ledger, rows):
    if not rows:
        return
    write_header = not ledger.exists()
    ledger.parent.mkdir(exist_ok=True)
    with open(ledger, "a", newline="") as f:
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
    """One row for each Pier trial in jobs/ that used an API model and is not logged yet.
    Returns a dictionary: file -> rows."""
    already_logged = set()
    for ledger in LEDGERS.values():
        for row in read_ledger(ledger):
            if row["trial"]:
                already_logged.add(row["trial"])

    rows = {}
    for result_file in sorted((ROOT / "jobs").glob("*/*/result.json")):
        trial_folder = result_file.parent
        if trial_folder.name in already_logged:
            continue

        config = json.loads((trial_folder / "config.json").read_text())
        model = config.get("agent", {}).get("model_name") or ""
        ledger = ledger_of(model)
        if ledger is None:
            continue   # oracle runs do not use a model

        result = json.loads(result_file.read_text())
        agent = result.get("agent_result") or {}
        verifier = result.get("verifier_result") or {}
        reward = (verifier.get("rewards") or {}).get("reward")
        note = f"reward={reward}"
        if agent.get("cost_usd"):
            note += f" cost_usd={agent['cost_usd']}"
        if result.get("exception_info"):
            note += " exception=" + result["exception_info"]["exception_type"]

        rows.setdefault(ledger, []).append(make_row(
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
    rows = []
    for ledger in LEDGERS.values():
        rows.extend(read_ledger(ledger))
    for row in rows:
        if row["model"] not in totals:
            totals[row["model"]] = [0, 0, 0, 0]
        totals[row["model"]][0] += 1
        totals[row["model"]][1] += int(row["input_tokens"])
        totals[row["model"]][2] += int(row["cached_tokens"])
        totals[row["model"]][3] += int(row["output_tokens"])

    print(f"{'model':<30}{'calls/runs':>11}{'input':>12}{'cached':>12}{'output':>10}")
    for model, (count, input_tokens, cached_tokens, output_tokens) in totals.items():
        print(f"{model:<30}{count:>11}{input_tokens:>12,}{cached_tokens:>12,}{output_tokens:>10,}")


def main():
    args = sys.argv[1:]
    if args and args[0] == "--add":
        source, model, input_tokens, cached_tokens, output_tokens = args[1:6]
        note = " ".join(args[6:])
        date = datetime.now().isoformat(timespec="seconds")
        ledger = ledger_of(model)
        if ledger is None:
            sys.exit(f"unknown model {model}: it must start with one of {list(LEDGERS)}")
        add_rows(ledger, [make_row(date, source, model, input_tokens, cached_tokens,
                                   output_tokens, note=note)])
    elif args and args[0] == "--summary":
        pass
    else:
        new_rows = new_pier_runs()
        if not new_rows:
            print("added 0 run(s)")
        for ledger, rows in new_rows.items():
            add_rows(ledger, rows)
            print(f"added {len(rows)} run(s) to {ledger}")
    print_summary()


if __name__ == "__main__":
    main()
