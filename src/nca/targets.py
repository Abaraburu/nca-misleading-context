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


def changed_old_lines(patch):
    """For each file modified by the diff, the line numbers (in the old file) that the diff touches.

    A removed line counts as touched. An added line is attributed to the line just above it.
    Files created by the diff are skipped (they have no old version).
    """
    result = {}
    current_file = None
    is_new_file = False
    old_line = 0

    for line in patch.splitlines():
        if line.startswith("--- "):
            current_file = None
            is_new_file = (line == "--- /dev/null")
        elif line.startswith("+++ "):
            if line.startswith("+++ b/") and not is_new_file:
                current_file = line[len("+++ b/"):]
                result.setdefault(current_file, set())
        elif line.startswith("@@"):
            # "@@ -190,6 +190,9 @@": the old part starts at line 190
            old_part = line.split()[1]
            old_line = int(old_part[1:].split(",")[0])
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
