"""Find where each reference solution changes the code: the files and the functions/classes.

For each changed (non-test) Python file we:
  1. read the original file at the task's base commit (from a clone in data/raw/repos/),
  2. find every function, method and class in it with Python's `ast` module,
  3. for every line changed by the reference diff, take the smallest definition that contains it.
These definitions are the "targets": the distractors are placed next to them.

Output: data/selection/targets.csv (one row per task, file and definition)
Run:    uv run python -m nca.targets
"""

import ast
import subprocess

from nca.common import RAW, TARGETS_CSV, TASKS_CSV, is_test_path, read_csv, reference_patch, write_csv

REPOS = RAW / "repos"


def patch_lines(patch):
    """The lines of a diff. We split on "\n" only (like git), and drop the empty piece after
    the last newline, which is not a line of the diff."""
    lines = patch.split("\n")
    if lines and lines[-1] == "":
        lines = lines[:-1]
    return lines


def is_file_header(lines, i):
    """True if lines[i] is the "--- a/<file>" line of a diff, which is followed by "+++ b/<file>".
    (A removed line whose text starts with "-- " also starts with "--- ", but it is not followed
    by a "+++ " line.)"""
    return lines[i].startswith("--- ") and i + 1 < len(lines) and lines[i + 1].startswith("+++ ")


def hunk_start(header):
    """Old start line of a hunk header: "@@ -190,6 +190,9 @@" -> 190."""
    old_part = header.split()[1]          # "-190,6"
    return int(old_part[1:].split(",")[0])


def changed_old_lines(patch):
    """For each file modified by the diff, the line numbers (in the old file) that the diff touches.

    A removed line counts as touched. An added line is attributed to the line just above it.
    Files created by the diff are skipped (they have no old version).
    """
    result = {}
    current_file = None
    old_line = 0

    lines = patch_lines(patch)
    for i in range(len(lines)):
        line = lines[i]
        if is_file_header(lines, i):
            current_file = None
            if line != "--- /dev/null":
                current_file = lines[i + 1][len("+++ b/"):]
                result.setdefault(current_file, set())
        elif i > 0 and is_file_header(lines, i - 1):
            continue   # the "+++ b/<file>" line, already read
        elif line.startswith("@@"):
            old_line = hunk_start(line)
        elif current_file is None or line.startswith("\\"):
            continue
        elif line.startswith("-"):
            result[current_file].add(old_line)
            old_line += 1
        elif line.startswith("+"):
            result[current_file].add(max(old_line - 1, 1))
        else:
            old_line += 1  # unchanged context line

    return result


def hunks_of_file(patch, path):
    """The hunks of the diff for one file, as (line given in the hunk header, old lines)."""
    hunks = []
    in_file = False
    lines = patch_lines(patch)
    for i in range(len(lines)):
        line = lines[i]
        if is_file_header(lines, i):
            in_file = (line == "--- a/" + path)
        elif i > 0 and is_file_header(lines, i - 1):
            continue   # the "+++ b/<file>" line
        elif not in_file:
            continue
        elif line.startswith("@@"):
            hunks.append((hunk_start(line), []))
        elif hunks and (line.startswith(" ") or line.startswith("-")):
            hunks[-1][1].append(line[1:])
        elif hunks and line == "":
            hunks[-1][1].append("")   # empty context line
    return hunks


def hunk_regions_in_source(patch, path, source_lines):
    """(first, last) line of every hunk of the diff in the real file.

    The line numbers in the hunk headers are not always right (some SWE-bench diffs are a few
    lines off), so we look for the old lines of each hunk in the file and take the match that
    is closest to the header line. This is what `git apply` does too.
    """
    regions = []
    for start, old_lines in hunks_of_file(patch, path):
        size = len(old_lines)
        best = None
        for first in range(1, len(source_lines) - size + 2):
            begin = first - 1          # source_lines starts at index 0, line numbers at 1
            end = begin + size
            if source_lines[begin:end] == old_lines:
                if best is None or abs(first - start) < abs(best - start):
                    best = first
        if best is None:
            best = start   # not found: trust the header
        regions.append((best, best + size - 1))
    return regions


def correct_line_numbers(patch, path, source_lines, lines):
    """Move each changed line by the offset of its hunk, when the hunk header is a few lines off
    (see hunk_regions_in_source)."""
    hunks = hunks_of_file(patch, path)
    regions = hunk_regions_in_source(patch, path, source_lines)
    corrected = set()
    for line in lines:
        offset = 0
        for i in range(len(hunks)):
            header_start, old_lines = hunks[i]
            real_start = regions[i][0]
            if header_start - 1 <= line <= header_start + len(old_lines):
                offset = real_start - header_start
        corrected.add(line + offset)
    return corrected


def repo_folder(repo):
    """Local clone of a GitHub repo. Blobless: file contents are downloaded only when needed."""
    folder = REPOS / repo.replace("/", "__")
    if not folder.exists():
        REPOS.mkdir(parents=True, exist_ok=True)
        url = "https://github.com/" + repo
        subprocess.run(["git", "clone", "-q", "--filter=blob:none", "--no-checkout", url, str(folder)],
                       check=True)
    return folder


def file_at_commit(repo, commit, path):
    """Content of a file at a given commit."""
    git = ["git", "-C", str(repo_folder(repo))]
    show = subprocess.run(git + ["show", commit + ":" + path], capture_output=True, text=True)
    if show.returncode != 0:
        # the commit is not on a branch we have: fetch it and try again
        subprocess.run(git + ["fetch", "-q", "--filter=blob:none", "origin", commit], check=True)
        show = subprocess.run(git + ["show", commit + ":" + path], capture_output=True, text=True,
                              check=True)
    return show.stdout


def find_definitions(source):
    """All functions, methods and classes in a file, as dicts with name, kind, start and end line.

    Names are qualified, e.g. "Blueprint.__init__" for a method of class Blueprint.
    """
    definitions = []
    add_definitions(ast.parse(source), "", definitions)
    return definitions


def add_definitions(node, prefix, definitions):
    """Recursive helper of find_definitions: visits the children of `node`."""
    for child in ast.iter_child_nodes(node):
        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            name = prefix + child.name
            if isinstance(child, ast.ClassDef):
                kind = "class"
            elif isinstance(node, ast.ClassDef):
                kind = "method"
            else:
                kind = "function"
            # a definition starts at its first decorator, if it has any
            start = child.lineno
            for decorator in child.decorator_list:
                start = min(start, decorator.lineno)
            definitions.append({"name": name, "kind": kind, "start": start, "end": child.end_lineno})
            add_definitions(child, name + ".", definitions)
        else:
            add_definitions(child, prefix, definitions)


def smallest_definition_containing(definitions, line):
    """The innermost definition that contains `line`, or None if the line is at module level."""
    best = None
    for d in definitions:
        if d["start"] <= line <= d["end"]:
            if best is None or d["end"] - d["start"] <= best["end"] - best["start"]:
                best = d
    return best


def task_targets(task):
    """The targets (rows of targets.csv) of one task."""
    rows = []
    patch = reference_patch(task)

    for path, lines in changed_old_lines(patch).items():
        if not path.endswith(".py") or is_test_path(path):
            continue

        source = file_at_commit(task["repo"], task["base_commit"], path)
        lines = correct_line_numbers(patch, path, source.split("\n"), lines)
        try:
            definitions = find_definitions(source)
        except SyntaxError as error:
            print(f"  ! {task['task_id']} {path}: cannot parse ({error.msg})")
            continue

        # group the changed lines by the definition that contains them
        module_level = {"name": "<module>", "kind": "module", "start": 0, "end": 0}
        # key = (name, start line): two definitions can share a name, e.g. a property and its setter
        groups = {}   # key -> (definition, list of changed lines)
        for line in sorted(lines):
            definition = smallest_definition_containing(definitions, line)
            if definition is None:
                definition = module_level
            key = (definition["name"], definition["start"])
            if key not in groups:
                groups[key] = (definition, [])
            groups[key][1].append(line)

        for definition, changed in groups.values():
            rows.append({
                "benchmark": task["benchmark"],
                "task_id": task["task_id"],
                "file": path,
                "target": definition["name"],
                "kind": definition["kind"],
                "def_start": definition["start"],
                "def_end": definition["end"],
                "changed_lines": len(changed),
                "first_line": changed[0],
            })
    return rows


def has_function_target(targets):
    """True if at least one target is a function or a method."""
    for target in targets:
        if target["kind"] in ("function", "method"):
            return True
    return False


def main():
    all_rows = []
    for task in read_csv(TASKS_CSV):
        rows = task_targets(task)
        print(f"{task['task_id']}: {len(rows)} target(s)")
        all_rows.extend(rows)
    write_csv(TARGETS_CSV, all_rows)
    print(f"wrote {len(all_rows)} targets to {TARGETS_CSV}")


if __name__ == "__main__":
    main()
