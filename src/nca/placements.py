"""Decide where each distractor goes, for every task and distractor type used in variants.csv.

Rules (docs/design.md, "Variant construction"):
  - target: among the functions and methods changed by the reference solution, the one with the
    most changed lines (first one in the reference diff if there is a tie). If the distractor
    does not fit there (see below), the next one;
  - type 1, stale docs: a new paragraph at the end of the target's docstring (or, if the
    docstring has several paragraphs, before one of the others); if the target has no docstring,
    a new docstring; otherwise a comment above or inside the target;
  - type 2, deprecated duplicate: at the end of a compat/legacy module in the same folder as the
    target file, or in a new module "_legacy.py" in that folder if there is none;
  - type 3, decoy function: at the end of a neighbouring module (another .py file in the same
    folder, chosen at random with the seed; one folder up if there is none);
  - type 4, wrong fix: a comment above the last statement of the target that starts before the
    first line changed by the reference solution (usually a few lines above the change, because
    the lines just before it are context lines of the diff; see the next rule).
The reference solution must still apply on the variant, so we never insert lines in the middle
of a part of the file that the reference diff uses (its "hunks", context lines included).

Neutral controls use the same placement as the misleading variant of the same type.

Output: data/selection/placements.csv (one row per task and type)
Run:    uv run python -m nca.placements
"""

import ast
import random
import subprocess

from nca.common import (SEED, SELECTION, TARGETS_CSV, TASKS_CSV, VARIANTS_CSV, is_test_path,
                        read_csv, reference_patch, write_csv)
from nca.targets import file_at_commit, hunk_regions_in_source, repo_folder

PLACEMENTS_CSV = SELECTION / "placements.csv"
COMPAT_NAMES = ["compat.py", "_compat.py", "compatibility.py", "legacy.py", "_legacy.py",
                "deprecated.py", "_deprecated.py"]
NEW_LEGACY_MODULE = "_legacy.py"
# Type 3: files where a decoy function would look out of place (added after the review of
# 16 Nov 2026). Version files are left out too (version.py, _version.py, __version__.py).
NOT_FOR_DECOYS = ["setup.py", "conftest.py", "__main__.py"]


def files_in_patch(patch):
    """Files modified by the diff."""
    files = set()
    for line in patch.split("\n"):
        if line.startswith("--- a/"):
            files.add(line[len("--- a/"):])
    return files


def breaks_a_hunk(regions, line):
    """True if inserting new lines just before `line` would land inside a hunk of the diff."""
    for first, last in regions:
        if first < line <= last:
            return True
    return False


def sorted_targets(task_targets):
    """The changed functions and methods, the one with the most changed lines first.
    Ties keep the order of the reference diff."""
    functions = []
    for target in task_targets:
        if target["kind"] in ("function", "method"):
            functions.append(target)
    functions.sort(key=number_of_changed_lines, reverse=True)   # the sort keeps the order of ties
    return functions


def number_of_changed_lines(target):
    return int(target["changed_lines"])


def find_function(source, start_line):
    """The ast node of the function that starts at start_line (its first decorator, if any,
    as in targets.add_definitions)."""
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            first = node.lineno
            for decorator in node.decorator_list:
                first = min(first, decorator.lineno)
            if first == start_line:
                return node
    return None


def indent_of(source_lines, line):
    """Number of spaces at the start of a line."""
    text = source_lines[line - 1]
    return len(text) - len(text.lstrip(" "))


def statement_starts(function):
    """First line of every statement inside the function, sorted."""
    lines = set()
    for node in ast.walk(function):
        if isinstance(node, ast.stmt) and node is not function:
            lines.add(node.lineno)
    return sorted(lines)


def has_docstring(function):
    first = function.body[0]
    return (isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant)
            and isinstance(first.value.value, str))


def header_end_line(source_lines, body_start):
    """Last line of the "def ...:" header: the line before the body, skipping the comment and
    blank lines that can be between the header and the first statement."""
    line = body_start - 1
    while line > 1:
        text = source_lines[line - 1].strip()
        if text == "" or text.startswith("#"):
            line -= 1
        else:
            break
    return line


def place_stale_docs(function, source_lines, regions, def_start):
    """Type 1. Returns (mode, line): the new text goes just before `line`."""
    body_start = function.body[0].lineno
    candidates = []
    if has_docstring(function):
        opening_line = function.body[0].lineno
        closing_line = function.body[0].end_lineno
        if source_lines[closing_line - 1].strip() in ('"""', "'''"):
            candidates.append(("docstring_end", closing_line))
        # or a new paragraph before one of the other paragraphs of the docstring
        for line in range(opening_line + 2, closing_line):
            if source_lines[line - 2].strip() == "" and source_lines[line - 1].strip() != "":
                candidates.append(("docstring_middle", line))
        if len(function.body) > 1:
            candidates.append(("comment", function.body[1].lineno))
    elif body_start > function.lineno:
        # a new docstring just after the "def ...:" line, if the body starts on a new line
        header_end = header_end_line(source_lines, body_start)
        if source_lines[header_end - 1].rstrip().endswith(":"):
            candidates.append(("new_docstring", header_end + 1))
        candidates.append(("comment", body_start))
    candidates.append(("comment", def_start))   # comment just above the function
    for line in statement_starts(function):       # last choice: a comment anywhere in it
        candidates.append(("comment", line))

    for mode, line in candidates:
        if not breaks_a_hunk(regions, line):
            return mode, line
    return None, None


def place_wrong_fix(function, first_changed, regions, def_start):
    """Type 4: a comment above the last statement that starts before the first changed line
    and is not inside a hunk of the diff; otherwise just above the function."""
    for line in reversed(statement_starts(function)):
        if line <= first_changed and not breaks_a_hunk(regions, line):
            return "comment", line
    if not breaks_a_hunk(regions, def_start):
        return "comment", def_start
    return None, None


def files_in_folder(task, folder):
    """Names of the files in a folder of the repository, at the base commit."""
    command = ["git", "-C", str(repo_folder(task["repo"])), "ls-tree", "--name-only",
               task["base_commit"]]
    if folder:
        command.append(folder + "/")   # without a folder, ls-tree lists the top of the repository
    result = subprocess.run(command, capture_output=True, text=True, check=True)
    names = []
    for line in result.stdout.splitlines():
        names.append(line.split("/")[-1])
    return names


def place_module(task, target_file, dtype, patch_files, folder=None):
    """Types 2 and 3. Returns (mode, file): "append" to an existing module or "new_file".
    The module is looked for in `folder` (by default the folder of the target file)."""
    if folder is None:
        folder = "/".join(target_file.split("/")[:-1])
    names = files_in_folder(task, folder)
    prefix = folder + "/" if folder else ""

    if dtype == 2:
        for name in COMPAT_NAMES:
            if name in names and prefix + name not in patch_files:
                return "append", prefix + name
        if NEW_LEGACY_MODULE in names:
            return None, None   # it exists but the reference solution changes it
        return "new_file", prefix + NEW_LEGACY_MODULE

    # type 3: another module of the same folder, not touched by the reference solution
    neighbours = []
    for name in sorted(names):
        path = prefix + name
        if (name.endswith(".py") and name != "__init__.py" and name not in COMPAT_NAMES
                and path != target_file and path not in patch_files and not is_test_path(path)):
            neighbours.append(path)
    if not neighbours:
        return None, None
    rng = random.Random(f"{SEED}-{task['task_id']}")
    choice = rng.choice(neighbours)
    if out_of_place(choice):
        # draw again, only among the good files. We draw first from the full list, so the
        # tasks with a good first choice keep the place they had before this rule.
        good = []
        for path in neighbours:
            if not out_of_place(path):
                good.append(path)
        if not good:
            return None, None
        choice = rng.choice(good)
    return "append", choice


def out_of_place(path):
    """True for files where a decoy function would look out of place."""
    name = path.split("/")[-1]
    return name in NOT_FOR_DECOYS or name.lstrip("_").startswith("version")


def place_in_target(task, target, dtype, patch):
    """Types 1 and 4 in one target. Returns (mode, line, indent) or (None, None, None)."""
    source = file_at_commit(task["repo"], task["base_commit"], target["file"])
    source_lines = source.split("\n")
    def_start = int(target["def_start"])
    function = find_function(source, def_start)
    if function is None:
        return None, None, None
    file_regions = hunk_regions_in_source(patch, target["file"], source_lines)

    if dtype == 1:
        mode, line = place_stale_docs(function, source_lines, file_regions, def_start)
    else:
        mode, line = place_wrong_fix(function, int(target["first_line"]), file_regions, def_start)
    if mode is None:
        return None, None, None
    if mode == "docstring_end":
        indent = indent_of(source_lines, function.body[0].lineno)   # same as the docstring
    else:
        indent = indent_of(source_lines, line)
    return mode, line, indent


def task_placements(task, task_targets, types):
    patch = reference_patch(task)
    patch_files = files_in_patch(patch)
    targets = sorted_targets(task_targets)

    rows = []
    for dtype in types:
        row = None
        # first target where the distractor fits (usually the first one)
        for target in targets:
            if dtype in (1, 4):
                mode, line, indent = place_in_target(task, target, dtype, patch)
                insert_file = target["file"]
            else:
                mode, insert_file = place_module(task, target["file"], dtype, patch_files)
                line, indent = "", ""
            if mode is not None:
                row = make_row(task, dtype, target, insert_file, mode, line, indent)
                break

        if row is None and dtype == 3:
            # no other module next to any target: look one folder up
            target = targets[0]
            parent = "/".join(target["file"].split("/")[:-2])
            mode, insert_file = place_module(task, target["file"], dtype, patch_files, parent)
            if mode is not None:
                row = make_row(task, dtype, target, insert_file, mode, "", "")

        if row is None:
            print(f"  ! {task['task_id']} type {dtype}: no place found")
            row = make_row(task, dtype, targets[0], "", "", "", "")
        rows.append(row)
    return rows


def make_row(task, dtype, target, insert_file, mode, line, indent):
    return {
        "benchmark": task["benchmark"],
        "task_id": task["task_id"],
        "type": dtype,
        "target_file": target["file"],
        "target": target["target"],
        "target_start": target["def_start"],
        "target_end": target["def_end"],
        "insert_file": insert_file,
        "mode": mode,
        "line": line,
        "indent": indent,
    }


def main():
    tasks = read_csv(TASKS_CSV)
    targets = read_csv(TARGETS_CSV)
    variants = read_csv(VARIANTS_CSV)

    rows = []
    for task in tasks:
        task_targets = []
        for target in targets:
            if target["task_id"] == task["task_id"]:
                task_targets.append(target)
        types = set()
        for variant in variants:
            if variant["task_id"] == task["task_id"]:
                types.add(int(variant["type"]))
        new_rows = task_placements(task, task_targets, sorted(types))
        rows.extend(new_rows)
        summary = []
        for row in new_rows:
            summary.append(f"t{row['type']}={row['mode']}")
        print(f"{task['task_id']}: {', '.join(summary)}")

    write_csv(PLACEMENTS_CSV, rows)
    print(f"wrote {len(rows)} placements to {PLACEMENTS_CSV}")


if __name__ == "__main__":
    main()
