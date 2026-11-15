"""Paths and small helpers shared by the dataset scripts."""

import csv
import json
from pathlib import Path

# Folders of the project
ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
SELECTION = ROOT / "data" / "selection"
PROMPTS = ROOT / "data" / "prompts"            # prompts for the drafting LLMs
DRAFTS = ROOT / "data" / "drafts"              # their answers
DISTRACTORS = ROOT / "data" / "distractors"    # the distractor texts used by the builder

# Files written by the dataset scripts
TASKS_CSV = SELECTION / "tasks.csv"
TARGETS_CSV = SELECTION / "targets.csv"
VARIANTS_CSV = SELECTION / "variants.csv"

# Seed used for every random choice, so the dataset can be rebuilt exactly
SEED = 2026


def is_test_path(path):
    """True if the file is a test file (we never put distractors in tests)."""
    parts = path.lower().split("/")
    file_name = parts[-1]
    folders = parts[:-1]

    for folder in folders:
        if folder in ("test", "tests", "testing"):
            return True
    if file_name.startswith("test_") or file_name.endswith("_test.py"):
        return True
    if file_name == "conftest.py":
        return True
    return False


def task_folder(task):
    """Folder of the original task (Harbor format) in data/raw/."""
    if task["benchmark"] == "swe-bench-verified":
        return RAW / "swe-bench-verified" / task["task_id"]
    else:
        return RAW / "deep-swe" / "tasks" / task["task_id"]


def reference_patch(task):
    """The reference solution (a git diff) of a task."""
    if task["benchmark"] == "swe-bench-verified":
        config_file = RAW / "swe-bench-verified" / task["task_id"] / "tests" / "config.json"
        config = json.loads(config_file.read_text())
        return config["patch"]
    else:
        patch_file = RAW / "deep-swe" / "tasks" / task["task_id"] / "solution" / "solution.patch"
        return patch_file.read_text()


def read_csv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
