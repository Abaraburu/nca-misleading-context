"""Decide which distractor types each task gets, and which LLM drafts each distractor.

Design (docs/design.md):
  - 4 distractor types, 30 misleading variants each, 15 on SWE-bench and 15 on DeepSWE;
  - so each task gets 2 misleading variants of 2 different types (60 x 2 = 120 = 4 types x 30);
  - for each type, 15 variants are drafted with Gemini and 15 with the second LLM;
  - neutral controls: same format, size and position as a distractor type, but unrelated content.
    Every task gets one neutral control (60, 15 per type), with the type taken from its two
    misleading types. Only 24 of them are "core" (6 per type, 3 per type per benchmark) and are
    run now. The other 36 are "plan_b": run only if time and credits are left at the end.
    Choosing all 60 now means that going from 24 to 60 only adds rows and never changes the 24.
Every task can take any type, because select_tasks only keeps tasks with a function target.

Output: data/selection/variants.csv (one row per variant)
Run:    uv run python -m nca.assign
"""

import random

from nca.common import SEED, TASKS_CSV, VARIANTS_CSV, read_csv, write_csv

TYPES = {1: "stale_docs", 2: "deprecated_duplicate", 3: "decoy_function", 4: "wrong_fix_comment"}
BENCHMARKS = ["swe-bench-verified", "deep-swe"]
PER_TYPE_PER_BENCHMARK = 15

# Neutral controls of each type in each benchmark (15 per type in total).
NEUTRALS_PER_TYPE = {
    "swe-bench-verified": {1: 8, 2: 8, 3: 7, 4: 7},
    "deep-swe": {1: 7, 2: 7, 3: 8, 4: 8},
}
CORE_NEUTRALS_PER_TYPE_PER_BENCHMARK = 3


def give_two_types_to_each_task(task_ids, rng):
    """Return {task_id: (type_a, type_b)} with two different types per task and every type used
    exactly PER_TYPE_PER_BENCHMARK times.

    We put 15 copies of each type in a list, shuffle it and hand out the types two at a time.
    If some task gets the same type twice, we shuffle again.
    """
    while True:
        slots = []
        for dtype in TYPES:
            slots.extend([dtype] * PER_TYPE_PER_BENCHMARK)
        rng.shuffle(slots)

        pairs = {}
        for i, task_id in enumerate(task_ids):
            pairs[task_id] = (slots[2 * i], slots[2 * i + 1])

        all_different = True
        for type_a, type_b in pairs.values():
            if type_a == type_b:
                all_different = False
        if all_different:
            return pairs


def choose_drafting_llm(rows, rng):
    """For each type, 15 variants drafted with Gemini and 15 with the second LLM ("llm2").

    Within a type, each benchmark has 15 variants: we give 8 to one LLM and 7 to the other,
    alternating which one gets 8, so the totals per type are 15 + 15.
    """
    for i, dtype in enumerate(TYPES):
        for j, benchmark in enumerate(BENCHMARKS):
            group = []
            for row in rows:
                if row["type"] == dtype and row["benchmark"] == benchmark:
                    group.append(row)
            rng.shuffle(group)

            if (i + j) % 2 == 0:
                n_gemini = 8
            else:
                n_gemini = 7
            for k, row in enumerate(group):
                if k < n_gemini:
                    row["drafting_llm"] = "gemini"
                else:
                    row["drafting_llm"] = "llm2"


def choose_neutral_types(pairs, wanted, rng):
    """Return {task_id: type}: for each task one of its two misleading types, so that each type
    is chosen exactly wanted[type] times. We draw at random and try again until the counts match.
    """
    for attempt in range(100000):
        chosen = {}
        counts = {}
        for dtype in TYPES:
            counts[dtype] = 0
        for task_id, types in pairs.items():
            dtype = rng.choice(types)
            chosen[task_id] = dtype
            counts[dtype] += 1
        if counts == wanted:
            return chosen
    raise RuntimeError("no choice of neutral types gives the wanted counts")


def neutral_rows(benchmark, pairs, rng):
    """The 30 neutral controls of one benchmark, with the "core" ones marked."""
    neutral_type = choose_neutral_types(pairs, NEUTRALS_PER_TYPE[benchmark], rng)

    rows = []
    for dtype in TYPES:
        task_ids = []
        for task_id in pairs:
            if neutral_type[task_id] == dtype:
                task_ids.append(task_id)
        rng.shuffle(task_ids)
        for k, task_id in enumerate(task_ids):
            if k < CORE_NEUTRALS_PER_TYPE_PER_BENCHMARK:
                core = "core"
            else:
                core = "plan_b"
            rows.append({
                "variant_id": f"{task_id}__n{dtype}",
                "benchmark": benchmark,
                "task_id": task_id,
                "type": dtype,
                "type_name": TYPES[dtype],
                "condition": "neutral",
                "core": core,
            })
    return rows


def choose_drafting_llm_for_neutrals(rows, rng):
    """For each type: the 6 core neutrals are split 3 Gemini + 3 second LLM, and the 15 neutrals
    together (core + plan_b) are split 8 + 7. We shuffle, put the core ones first and alternate.
    """
    for i, dtype in enumerate(TYPES):
        core_rows = []
        plan_b_rows = []
        for row in rows:
            if row["type"] == dtype and row["core"] == "core":
                core_rows.append(row)
            elif row["type"] == dtype:
                plan_b_rows.append(row)
        rng.shuffle(core_rows)
        rng.shuffle(plan_b_rows)

        llms = ["gemini", "llm2"]
        if i % 2 == 1:
            llms = ["llm2", "gemini"]   # so Gemini does not always get the extra one
        for k, row in enumerate(core_rows + plan_b_rows):
            row["drafting_llm"] = llms[k % 2]


def print_balance(rows):
    for condition in ["misleading", "neutral"]:
        print(condition)
        for dtype, name in TYPES.items():
            counts = {}
            for row in rows:
                if row["condition"] == condition and row["type"] == dtype:
                    key = row["benchmark"] + "/" + row["drafting_llm"] + "/" + row["core"]
                    counts[key] = counts.get(key, 0) + 1
            print(f"  type {dtype} {name}: {dict(sorted(counts.items()))}")


def main():
    rng = random.Random(SEED)
    tasks = read_csv(TASKS_CSV)

    # misleading variants
    rows = []
    pairs_by_benchmark = {}
    for benchmark in BENCHMARKS:
        task_ids = [task["task_id"] for task in tasks if task["benchmark"] == benchmark]
        pairs = give_two_types_to_each_task(task_ids, rng)
        pairs_by_benchmark[benchmark] = pairs
        for task_id, types in pairs.items():
            for dtype in types:
                rows.append({
                    "variant_id": f"{task_id}__t{dtype}",
                    "benchmark": benchmark,
                    "task_id": task_id,
                    "type": dtype,
                    "type_name": TYPES[dtype],
                    "condition": "misleading",
                    "core": "core",   # "core" / "plan_b" only matters for neutral controls
                })
    choose_drafting_llm(rows, rng)

    # neutral controls (chosen after the misleading variants, so those do not change)
    neutrals = []
    for benchmark in BENCHMARKS:
        neutrals.extend(neutral_rows(benchmark, pairs_by_benchmark[benchmark], rng))
    choose_drafting_llm_for_neutrals(neutrals, rng)
    rows.extend(neutrals)

    rows.sort(key=lambda row: (row["benchmark"], row["task_id"], row["condition"], row["type"]))
    write_csv(VARIANTS_CSV, rows)
    print(f"wrote {len(rows)} variants to {VARIANTS_CSV}")
    print_balance(rows)


if __name__ == "__main__":
    main()
