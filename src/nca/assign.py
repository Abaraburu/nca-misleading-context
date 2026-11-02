"""Decide which distractor types each task gets, and which LLM drafts each distractor.

Design (docs/design.md):
  - 4 distractor types, 30 variants each, 15 on SWE-bench and 15 on DeepSWE;
  - so each task gets 2 variants of 2 different types (60 tasks x 2 = 120 = 4 types x 30);
  - for each type, 15 variants are drafted with Gemini and 15 with the second LLM.
Every task can take any type, because select_tasks only keeps tasks with a function target.

Output: data/selection/variants.csv (one row per variant)
Run:    uv run python -m nca.assign
"""

import random

from nca.common import SEED, TASKS_CSV, VARIANTS_CSV, read_csv, write_csv

TYPES = {1: "stale_docs", 2: "deprecated_duplicate", 3: "decoy_function", 4: "wrong_fix_comment"}
BENCHMARKS = ["swe-bench-verified", "deep-swe"]
PER_TYPE_PER_BENCHMARK = 15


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


def main():
    rng = random.Random(SEED)
    tasks = read_csv(TASKS_CSV)

    rows = []
    for benchmark in BENCHMARKS:
        task_ids = [task["task_id"] for task in tasks if task["benchmark"] == benchmark]
        pairs = give_two_types_to_each_task(task_ids, rng)
        for task_id, types in pairs.items():
            for dtype in types:
                rows.append({
                    "variant_id": f"{task_id}__t{dtype}",
                    "benchmark": benchmark,
                    "task_id": task_id,
                    "type": dtype,
                    "type_name": TYPES[dtype],
                })

    choose_drafting_llm(rows, rng)
    rows.sort(key=lambda row: (row["benchmark"], row["task_id"], row["type"]))
    write_csv(VARIANTS_CSV, rows)
    print(f"wrote {len(rows)} variants to {VARIANTS_CSV}")

    # quick check of the balance
    for dtype, name in TYPES.items():
        counts = {}
        for row in rows:
            if row["type"] == dtype:
                key = row["benchmark"] + "/" + row["drafting_llm"]
                counts[key] = counts.get(key, 0) + 1
        print(f"  type {dtype} {name}: {counts}")


if __name__ == "__main__":
    main()
