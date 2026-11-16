"""Build the Harbor task folder of every variant that has a distractor text.

For each variant in data/selection/variants.csv with a file data/distractors/<variant_id>.txt:
  1. insert the text in the repository at the place given by data/selection/placements.csv
     (as a docstring, a comment or a function, depending on the type). For types 2 and 3 the
     function goes into another file, so we add the imports it needs (see "imports" below);
  2. in a temporary checkout of the repository at the base commit, check that:
     - the changed files are still valid Python,
     - the reference solution still applies,
     and compute the id of the base commit with the distractor folded into it (see
     scripts/apply_distractor.sh, which does the same inside the Docker image);
  3. copy the original task to data/variants/<variant_id>/ and change it:
     - the agent's Docker image gets the distractor (environment/Dockerfile);
     - for DeepSWE also the verifier's image (tests/Dockerfile), and the task does not use the
       prebuilt image anymore, so that Docker builds it with the distractor;
     - every reference to the old base commit points to the new one.

The text files are written in project step 3, distractor drafting (drafted with an LLM,
reviewed by hand).
What the text is, per type:
  1 stale docs, 4 wrong fix: plain text, without quotes or "#" (the script adds them);
  2 deprecated duplicate, 3 decoy function: Python code of one function, not indented.

Run:    uv run python -m nca.build_variants [variant_id ...]     (default: all with a text)
"""

import ast
import builtins
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from nca.common import (DISTRACTORS, ROOT, TASKS_CSV, VARIANTS_CSV, read_csv, reference_patch,
                        task_folder)
from nca.placements import PLACEMENTS_CSV
from nca.targets import file_at_commit, repo_folder

VARIANTS = ROOT / "data" / "variants"
APPLY_SCRIPT = ROOT / "scripts" / "apply_distractor.sh"

NEW_LEGACY_MODULE_HEADER = '"""Deprecated helpers kept for backward compatibility."""\n'


# ---------- 1. insert the text ----------

def comment_lines(text, indent):
    lines = []
    for line in text.strip().splitlines():
        if line.strip():
            lines.append(" " * indent + "# " + line.rstrip())
        else:
            lines.append(" " * indent + "#")
    return lines


def indented_lines(text, indent):
    lines = []
    for line in text.strip().splitlines():
        if line.strip():
            lines.append(" " * indent + line.rstrip())
        else:
            lines.append("")
    return lines


def text_to_insert(text, mode, indent):
    """The lines to insert for types 1 and 4."""
    if mode == "comment":
        return comment_lines(text, indent)
    if mode == "docstring_end":
        return [""] + indented_lines(text, indent)          # new last paragraph
    if mode == "docstring_middle":
        return indented_lines(text, indent) + [""]          # new paragraph before another one
    if mode == "new_docstring":
        # """First line
        # other lines
        # """
        lines = indented_lines(text, indent)
        first_line = text.strip().splitlines()[0].strip()
        if len(lines) == 1:
            return [" " * indent + '"""' + first_line + '"""']
        lines[0] = " " * indent + '"""' + first_line
        lines.append(" " * indent + '"""')
        return lines
    raise ValueError("unknown mode " + mode)


def the_function(code):
    """The (first) function in a piece of code, as an ast node."""
    for node in ast.parse(code).body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            return node
    raise RuntimeError("the distractor text has no function")


def function_name(code):
    """Name of the function in a piece of code."""
    return the_function(code).name


def top_level_nodes(source):
    """The statements at the top level of a module, also the ones inside a top-level if or try
    (for example "try: import x  except ImportError: ...")."""
    nodes = []
    for node in ast.parse(source).body:
        nodes.append(node)
        if isinstance(node, ast.If):
            nodes += node.body + node.orelse
        if isinstance(node, ast.Try):
            nodes += node.body + node.orelse + node.finalbody
            for handler in node.handlers:
                nodes += handler.body
    return nodes


def top_level_names(source):
    """Names that a module has at the top level: functions, classes, variables and imports.
    The existing module may also have async functions."""
    names = set()
    for node in top_level_nodes(source):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(node.name)
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    names.add(target.id)
        elif isinstance(node, (ast.AnnAssign, ast.AugAssign)):
            if isinstance(node.target, ast.Name):
                names.add(node.target.id)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            for alias in node.names:
                if alias.asname:
                    names.add(alias.asname)
                elif alias.name != "*":
                    names.add(alias.name.split(".")[0])   # "import os.path" gives "os"
    return names


# ---------- imports for types 2 and 3 ----------
# The LLM saw the original function in its own module, but the new function goes into another
# file. So it can use names (classes, functions, modules) that this file does not have. We add
# the imports that it needs, taken from the file of the original function.

def names_used(code):
    """Names that the function in code uses but does not define itself (builtins left out)."""
    function = the_function(code.strip())
    defined = {function.name}
    used = set()
    for node in ast.walk(function):
        if isinstance(node, ast.arg):
            defined.add(node.arg)
        elif isinstance(node, ast.Name):
            if isinstance(node.ctx, ast.Load):
                used.add(node.id)
            else:
                defined.add(node.id)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            defined.add(node.name)
        elif isinstance(node, ast.ExceptHandler) and node.name:
            defined.add(node.name)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            for alias in node.names:
                defined.add(alias.asname or alias.name.split(".")[0])
    return used - defined - set(dir(builtins))


def module_name(path):
    """"src/adaptix/_internal/x.py" -> "adaptix._internal.x"."""
    for prefix in ["src/", "lib/"]:
        if path.startswith(prefix):
            path = path[len(prefix):]
    path = path[:-len(".py")]
    if path.endswith("/__init__"):
        path = path[:-len("/__init__")]
    return path.replace("/", ".")


def absolute_module(node, path):
    """The module of "from <module> import ..." in the file path, also for relative imports:
    in sympy/core/mod.py, "from .add import Add" is from sympy.core.add."""
    if node.level == 0:
        return node.module
    parts = module_name(path).split(".")
    if not path.endswith("__init__.py"):
        parts = parts[:-1]                   # the package of the module
    parts = parts[:len(parts) - (node.level - 1)]
    if node.module:
        parts.append(node.module)
    return ".".join(parts)


def import_line_of_each_name(source, path):
    """{name: import line} for the names that the file imports. The imports at the top level
    come first. Then the imports inside functions: the original function may import some
    names itself (and the LLM was asked not to write imports).
    Simple on purpose: after "import a.b", a later "import a.c" is not kept."""
    nodes = top_level_nodes(source) + list(ast.walk(ast.parse(source)))
    lines = {}
    for node in nodes:
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.asname:
                    name, line = alias.asname, f"import {alias.name} as {alias.asname}"
                else:
                    name, line = alias.name.split(".")[0], f"import {alias.name}"
                if name not in lines:
                    lines[name] = line
        elif isinstance(node, ast.ImportFrom):
            module = absolute_module(node, path)
            for alias in node.names:
                if alias.asname:
                    name = alias.asname
                    line = f"from {module} import {alias.name} as {alias.asname}"
                else:
                    name, line = alias.name, f"from {module} import {alias.name}"
                if name != "*" and name not in lines:
                    lines[name] = line
    return lines


def import_lines(task, placement, text, insert_source):
    """The import lines for the names that the new function needs and its new file does not
    have. If the file of the original function imports the name, we copy that import.
    If it defines the name, we write "from <its module> import <name>"."""
    missing = names_used(text) - top_level_names(insert_source)
    if not missing:
        return []
    target_file = placement["target_file"]
    target_source = file_at_commit(task["repo"], task["base_commit"], target_file)
    known = import_line_of_each_name(target_source, target_file)
    unknown = missing - top_level_names(target_source) - set(known)
    if unknown:
        raise RuntimeError("the function uses names that exist nowhere: "
                           + ", ".join(sorted(unknown)))

    plain = []          # "import x" lines
    from_names = {}     # module -> what to import from it ("a", "b as c")
    for name in sorted(missing):
        line = known.get(name, f"from {module_name(target_file)} import {name}")
        if line.startswith("from "):
            module, what = line[len("from "):].split(" import ")
            from_names.setdefault(module, []).append(what)
        elif line not in plain:
            plain.append(line)

    lines = sorted(plain)
    for module in sorted(from_names):
        line = f"from {module} import {', '.join(from_names[module])}"
        if len(line) <= 90:
            lines.append(line)
        else:
            # too long for one line: one name per line
            lines.append(f"from {module} import (")
            for what in from_names[module]:
                lines.append("    " + what + ",")
            lines.append(")")
    return lines


def add_local_imports(code, lines):
    """Put the import lines at the start of the function body, after the docstring.
    There they run only when the function is called, and nothing calls it. So they cannot
    change the tests or cause circular imports."""
    if not lines:
        return code
    code = code.strip()
    function = the_function(code)
    first = function.body[0]
    if first.lineno == function.lineno:
        raise RuntimeError("the function is on one line, no place for the imports")
    indent = " " * first.col_offset
    if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant):
        after = first.end_lineno     # after the docstring
    else:
        after = first.lineno - 1
    code_lines = code.split("\n")
    new_lines = []
    for line in lines:
        new_lines.append(indent + line)
    return "\n".join(code_lines[:after] + new_lines + code_lines[after:]) + "\n"


def new_file_contents(task, placement, text):
    """{path: new content} of the files changed by the distractor."""
    path = placement["insert_file"]
    mode = placement["mode"]

    if mode == "new_file":
        # nobody imports the new module, so the imports go at the top, as usual
        header = NEW_LEGACY_MODULE_HEADER
        lines = import_lines(task, placement, text, "")
        if lines:
            header += "\n" + "\n".join(lines) + "\n"
        return {path: header + "\n\n" + text.strip() + "\n"}

    source = file_at_commit(task["repo"], task["base_commit"], path)
    if mode == "append":
        # the new function must not have the name of something that already exists
        new_name = function_name(text)
        if new_name in top_level_names(source):
            raise RuntimeError(f"{path} already has a definition called {new_name}")
        text = add_local_imports(text, import_lines(task, placement, text, source))
        if not source.endswith("\n"):
            source += "\n"
        return {path: source + "\n\n" + text.strip() + "\n"}

    # types 1 and 4: insert lines just before line number placement["line"]
    # (split on "\n" only, so that the line numbers are the same as in placements.py)
    lines = source.split("\n")
    before = int(placement["line"]) - 1   # number of lines that stay above the new ones
    new_lines = text_to_insert(text, mode, int(placement["indent"]))
    if mode == "docstring_end" and lines[before - 1].strip() == "":
        new_lines = new_lines[1:]   # the docstring already ends with an empty line
    lines = lines[:before] + new_lines + lines[before:]
    return {path: "\n".join(lines)}


# ---------- 2. check in a temporary checkout ----------

def git(folder, *args, env=None):
    return subprocess.run(["git", "-C", str(folder)] + list(args), capture_output=True, text=True,
                          env=env)


def check_and_get_commit(task, contents, work):
    """Apply the new contents in a checkout at the base commit, check them, and return
    (distractor patch, new base commit id). Raises an error if a check fails."""
    clone = repo_folder(task["repo"])
    checkout = work / "checkout"
    result = git(clone, "worktree", "add", "-q", "--detach", str(checkout), task["base_commit"])
    if result.returncode != 0:
        raise RuntimeError("cannot check out the base commit: " + result.stderr)
    try:
        for path, content in contents.items():
            try:
                ast.parse(content)
            except SyntaxError as error:
                raise RuntimeError(f"{path} is not valid Python after the insertion: {error}")
            (checkout / path).write_text(content)
            git(checkout, "add", path)

        patch = git(checkout, "diff", "--cached", "--binary").stdout

        reference = work / "reference.patch"
        reference.write_text(reference_patch(task))
        result = git(checkout, "apply", "--check", str(reference))
        if result.returncode != 0:
            raise RuntimeError("the reference solution does not apply anymore: " + result.stderr)

        # fold the distractor into the base commit, exactly like apply_distractor.sh
        env = dict(os.environ)
        env["GIT_COMMITTER_NAME"] = git(checkout, "log", "-1", "--format=%cn").stdout.strip()
        env["GIT_COMMITTER_EMAIL"] = git(checkout, "log", "-1", "--format=%ce").stdout.strip()
        env["GIT_COMMITTER_DATE"] = git(checkout, "log", "-1", "--format=%cI").stdout.strip()
        result = git(checkout, "-c", "commit.gpgsign=false", "commit", "-q", "--amend", "--no-edit",
                     "--no-verify", "--cleanup=verbatim", "--allow-empty-message", env=env)
        if result.returncode != 0:
            raise RuntimeError("commit failed: " + result.stderr)
        new_commit = git(checkout, "rev-parse", "HEAD").stdout.strip()
    finally:
        git(clone, "worktree", "remove", "--force", str(checkout))
    return patch, new_commit


# ---------- 3. write the variant task ----------

DOCKER_LINES = """
# Variant: put the distractor in the repository (see apply_distractor.sh)
COPY distractor.patch apply_distractor.sh /tmp/
RUN sh /tmp/apply_distractor.sh {repo_dir} {base} {commit}
"""


def write_variant(task, variant, patch, new_commit, target=None):
    """Write the task folder of the variant (by default in data/variants/<variant_id>)."""
    source = task_folder(task)
    if target is None:
        target = VARIANTS / variant["variant_id"]
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(source, target)

    if task["benchmark"] == "swe-bench-verified":
        repo_dir = "/testbed"
    else:
        repo_dir = "/app"
    docker_lines = DOCKER_LINES.format(repo_dir=repo_dir, base=task["base_commit"], commit=new_commit)

    # agent image
    (target / "environment" / "distractor.patch").write_text(patch)
    shutil.copy(APPLY_SCRIPT, target / "environment" / "apply_distractor.sh")
    task_toml = (target / "task.toml").read_text()
    if task["benchmark"] == "swe-bench-verified":
        dockerfile = (target / "environment" / "Dockerfile").read_text()
        (target / "environment" / "Dockerfile").write_text(dockerfile + docker_lines)
    else:
        # DeepSWE: start from the prebuilt image and build on top of it
        image = None
        new_toml_lines = []
        for line in task_toml.splitlines():
            if line.startswith("docker_image = "):
                # docker_image = "public.ecr.aws/...:tag"
                image = line.split("=", 1)[1].strip().strip('"')
            else:
                new_toml_lines.append(line)
        if image is None:
            raise RuntimeError("no docker_image in task.toml")
        task_toml = "\n".join(new_toml_lines) + "\n"
        (target / "environment" / "Dockerfile").write_text("FROM " + image + "\n" + docker_lines)

        # verifier image (built from tests/)
        (target / "tests" / "distractor.patch").write_text(patch)
        shutil.copy(APPLY_SCRIPT, target / "tests" / "apply_distractor.sh")
        dockerfile = (target / "tests" / "Dockerfile").read_text()
        (target / "tests" / "Dockerfile").write_text(dockerfile + docker_lines)

    # the task name and the base commit
    suffix = "__" + variant["variant_id"].split("__")[-1]
    new_toml_lines = []
    for line in task_toml.splitlines():
        if line.startswith("name = ") and line.endswith('"'):
            new_line = line[:-1] + suffix + '"'   # name = "swe-bench/<task>__t1"
        else:
            new_line = line
        new_toml_lines.append(new_line)
    task_toml = "\n".join(new_toml_lines) + "\n"
    (target / "task.toml").write_text(task_toml.replace(task["base_commit"], new_commit))
    for path in (target / "tests").iterdir():
        if path.suffix in (".sh", ".json", ".py"):
            text = path.read_text()
            if task["base_commit"] in text:
                path.write_text(text.replace(task["base_commit"], new_commit))
    return target


# ---------- main ----------

def main():
    tasks = {}
    for task in read_csv(TASKS_CSV):
        tasks[task["task_id"]] = task
    placements = {}
    for row in read_csv(PLACEMENTS_CSV):
        placements[(row["task_id"], row["type"])] = row

    wanted = sys.argv[1:]
    built = 0
    failed = 0
    for variant in read_csv(VARIANTS_CSV):
        text_file = DISTRACTORS / (variant["variant_id"] + ".txt")
        if wanted and variant["variant_id"] not in wanted:
            continue
        if not text_file.exists():
            continue

        task = tasks[variant["task_id"]]
        placement = placements[(variant["task_id"], variant["type"])]
        if placement["mode"] == "":
            print(f"FAILED  {variant['variant_id']}: no place for the distractor")
            failed += 1
            continue
        try:
            contents = new_file_contents(task, placement, text_file.read_text())
            with tempfile.TemporaryDirectory() as work:
                patch, new_commit = check_and_get_commit(task, contents, Path(work))
            folder = write_variant(task, variant, patch, new_commit)
            print(f"ok      {variant['variant_id']} -> {folder.relative_to(ROOT)}")
            built += 1
        except (RuntimeError, ValueError) as error:
            print(f"FAILED  {variant['variant_id']}: {error}")
            failed += 1
    print(f"built {built} variant(s), {failed} failed")


if __name__ == "__main__":
    main()
