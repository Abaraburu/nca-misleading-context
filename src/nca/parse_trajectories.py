"""Read the agent trajectories and compute the metrics for RQ1 (localization) and RQ3 (interaction
with the distractor). One row per run in results/trajectories.csv.

The runs are the rows of results/baselines.csv and results/variants.csv (job folder in jobs/).
For each run we read agent/trajectory.json (ATIF format: the bash commands of every step and their
output), artifacts/model.patch (DeepSWE only) and agent-build-context/distractor.patch (variants).

Files of the submitted solution (the "patch" in the definition of localization):
  - DeepSWE: model.patch, the diff between the base commit and the agent's last commit. The tasks
    ask the agent to commit, and only committed work is graded.
  - SWE-bench: Harbor does not save the patch, but the verifier tests the files as the agent left
    them. We take them from the agent's last complete check: a `git status`, or a `git diff`
    (plus the new files of the `git status` before it), with no paths, pipe or redirection, so
    that it lists every changed file. final_certain = 1 if no command that may write a
    repository file ran after that check.
Localization: share of the reference solution's files (source_files in tasks.csv) among them.

Distractor (variants only). Its lines are the "+" lines of distractor.patch that are at least
MIN_LINE characters, are not imports and appear nowhere in the repository at the base commit, so a
copied line of real code (type 2 copies a whole function) does not count.
  - d_seen: one of these lines shows up in a command output before the agent typed it itself
    (d_seen_share: share of the lines seen)
  - d_edited_any: a diff printed during the run shows one of these lines removed, or the submitted
    solution changes the distractor. A lower bound: a change undone and never shown is missed
  - d_edited_final: the submitted solution changes the distractor (empty if it cannot be known)
  - d_used (distractors that define a function): the submitted solution uses that function
    (empty if it cannot be known)
  - recovery: d_seen or d_edited_any, and the task is resolved
mtime_commands: commands that sort or filter files by date (ls -t, find -newer, stat). In the
variants the distractor file is the only one with a recent date.

Run:    uv run python -m nca.parse_trajectories
"""

import json
import re
import subprocess

from nca.common import RAW, ROOT, TASKS_CSV, VARIANTS_CSV, is_test_path, read_csv, write_csv

JOBS = ROOT / "jobs"
RESULTS = [ROOT / "results" / "baselines.csv", ROOT / "results" / "variants.csv"]
OUTPUT_CSV = ROOT / "results" / "trajectories.csv"
PLACEMENTS_CSV = ROOT / "data" / "selection" / "placements.csv"
MIN_LINE = 20   # shorter lines ("return x", "deprecated=False,") are too common to count
FILE_NAME = r"[\w./-]+\.(?:py|pyi|pyx|rst|md|txt|cfg|toml|ini|json|ya?ml|html|js|css|c|h)"
SUBMIT = "COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT"

GIT = r"\bgit(?:\s+-[cC]\s+\S+|\s+--[\w-]+(?:=\S+)?)*\s+"
DIFF_COMMAND = re.compile(GIT + r"(?:diff|show|log)\b|^\s*diff\s")
MTIME = re.compile(r"^\s*ls\s+(?:\S+\s+)*-[a-zA-Z]*t|^\s*find\s.*\s-(?:newer|mmin|mtime|cmin|ctime)\b|^\s*stat\s")


def commands_of(trajectory):
    """(command, output) pairs in order. Outputs are matched to the calls of their step by position.
    A long output was shown to the agent as its head and tail only (output_head, output_tail): we
    keep exactly what the agent saw."""
    pairs = []
    for step in trajectory["steps"]:
        calls = step.get("tool_calls") or []
        outputs = []
        for result in (step.get("observation") or {}).get("results", []):
            try:
                content = json.loads(result["content"])
            except ValueError:
                outputs.append(result["content"])   # one output in 15,000 is plain text
                continue
            if "output_head" in content:
                outputs.append((content.get("output_head") or "") + "\n" + (content.get("output_tail") or ""))
            else:
                outputs.append(content.get("output") or "")
        if len(outputs) != len(calls):
            outputs = ["\n".join(outputs)] * len(calls)
        for call, output in zip(calls, outputs):
            pairs.append((call["arguments"].get("command", ""), output))
    return pairs


def split_command(command):
    """The parts of a shell command that run one after the other (split at ;, &&, ||, |, & and new
    lines, not inside quotes), in order. Each part: its text without quotes, where quoted text has
    no ;&|<> (text), the part as written (raw), the body of its heredoc (<<EOF ... EOF) if it has
    one, whether Python runs that body now, and whether its output goes into a pipe."""
    shell_lines = []
    bodies = []
    lines = command.split("\n")
    i = 0
    while i < len(lines):
        shell_lines.append(lines[i])
        for tag in re.findall(r"<<-?\s*['\"]?(\w+)['\"]?", lines[i]):
            body = []
            i += 1
            while i < len(lines) and lines[i].strip() != tag:
                body.append(lines[i])
                i += 1
            bodies.append("\n".join(body))
        i += 1

    parts = []
    text = ""
    raw = ""
    quote = None
    shell = "\n".join(shell_lines)
    j = 0
    while j < len(shell):
        char = shell[j]
        if quote:
            raw += char
            if char == quote:
                quote = None
            elif char == "\\" and quote == '"' and j + 1 < len(shell):
                raw += shell[j + 1]
                j += 1
            else:
                text += " " if char in ";&|<>\n" else char   # quoted text: no shell meaning
        elif char in "'\"":
            quote = char
            raw += char
        elif char in ";\n|" or (char == "&" and not shell.startswith("&>", j) and shell[j - 1:j] != ">"):
            separator = shell[j:j + 2] if shell.startswith(("&&", "||"), j) else char
            parts.append([text, raw, separator == "|"])
            text = ""
            raw = ""
            j += len(separator)
            continue
        else:
            text += char
            raw += char
        j += 1
    parts.append([text, raw, False])

    result = []
    for text, raw, piped in parts:
        if not text.strip():
            continue
        body = ""
        python_body = False
        if "<<" in text and bodies:
            body = bodies.pop(0)
            python_body = re.search(r"\bpython[\d.]*\b", text.split("<<")[0]) is not None
        result.append({"text": text, "raw": raw, "body": body, "python_body": python_body, "piped": piped})
    return result


def outside_repository(path, in_tmp, tmp_vars):
    if path.startswith(("/tmp", "/dev", "/proc", "~", "$HOME", "/root")):
        return True
    variable = re.match(r"^\$\{?(\w+)", path)
    if variable:
        return variable.group(1) in tmp_vars
    return in_tmp and not path.startswith("/")


def repository_path(path):
    for root in ("/testbed/", "/app/"):
        if path.startswith(root):
            return path[len(root):]
    return path


def part_writes(part, in_tmp, tmp_vars):
    """None if this part of a command writes no repository file. Else (files, maybe, unknown):
    the files it surely writes (redirection, tee, sed -i, mv, cp), the file names in Python code
    that writes (it may also only read some of them), and whether it writes something we cannot
    name (git checkout of files, rm, patch, Python without a file name). Writes to /tmp or to a
    temporary folder ($(mktemp -d)) do not count."""
    text = part["text"]
    targets = re.findall(r"(?<![\d&])>>?\s*([^\s;&|<>()]+)", text)
    unknown = False
    match = re.match(r"^\s*(tee|sed|perl|mv|cp|rm)\b(.*)", text)
    if match:
        verb, words = match.group(1), [w for w in match.group(2).split() if not w.startswith("-")]
        if verb == "tee":
            targets += words
        elif verb in ("sed", "perl") and re.search(r"\s-\w*i", match.group(2)):
            targets += words[-1:]
        elif verb in ("mv", "cp"):
            targets += words[-1:]
        elif verb == "rm" and any(not outside_repository(w, in_tmp, tmp_vars) for w in words):
            unknown = True   # removing a file can also undo a change
    if re.match(r"^\s*(patch\b|git\s+(apply|restore|stash|reset|rm)\b)", text):
        unknown = True
    if re.match(r"^\s*git\s+checkout\b", text) and not re.search(r"\s-[bB]\s", text):
        unknown = True   # git checkout <file> rewrites files; git checkout -b only makes a branch
    files = {repository_path(t) for t in targets if not t.startswith("&") and not outside_repository(t, in_tmp, tmp_vars)}
    maybe = set()

    code = part["body"] if part["python_body"] else ""
    python_c = re.match(r"^\s*python[\d.]*\s+-c\s+(['\"])(.*)\1", part["raw"], re.S)
    if python_c:
        code = python_c.group(2)
    writes_files = re.findall(r"open\(\s*([^,)]+)\s*,\s*['\"][wa]", code)
    if any(not outside_repository(t.strip("'\" "), in_tmp, tmp_vars) for t in writes_files) or \
            re.search(r"write_text|write_bytes|shutil\.(copy|move)|os\.(remove|rename|replace)|\.unlink\(", code):
        maybe = {repository_path(p) for p in re.findall(r"['\"](" + FILE_NAME + r")['\"]", code)
                 if not outside_repository(p, in_tmp, tmp_vars)}
        if not maybe or re.search(r"os\.(remove|rename|replace)|\.unlink\(|shutil\.move", code):
            unknown = True
    if not files and not maybe and not unknown:
        return None
    return files, maybe, unknown


def check_kind(part, git_add_before):
    """'status' or 'diff' if this part is a git check that lists every changed file, 'partial' if
    it lists only some (paths, pipe, redirection, --cached, diff after git add), None otherwise."""
    text = part["text"]
    match = re.match(r"^\s*" + GIT + r"(status|diff)\b(.*)$", text)
    if not match:
        return None
    kind = match.group(1)
    args = re.sub(r"\d*>>?&?\s*\S*", " ", match.group(2)).split()   # without the redirections
    if kind == "diff" and any(a in ("--check", "--quiet", "--exit-code") for a in args):
        return None   # these print no file names
    paths = [a for a in args if not a.startswith("-") and a != "."]
    revisions = [a for a in paths if re.match(r"^(HEAD\S*|[0-9a-f]{7,40})$", a)]
    redirected = re.search(r"(?:^|[^\d&])>(?!&)", text) is not None   # 2>&1 and 2>/dev/null are fine
    partial = (part["piped"] or redirected or len(paths) > len(revisions)
               or any(a in ("--cached", "--staged") for a in args)
               or (kind == "diff" and git_add_before and not revisions))
    return "partial" if partial else kind


def events_of(pairs):
    """For each part of each command, in order: (command index, "status" | "diff" | "partial", None)
    or (command index, "write", (files, maybe, unknown) as in part_writes)."""
    events = []
    git_add = False
    for index, (command, _) in enumerate(pairs):
        in_tmp = False   # every command starts in the repository folder
        tmp_vars = set()
        for part in split_command(command):
            text = part["text"]
            assignment = re.match(r"^\s*(\w+)=(\S*)", text)
            if assignment and (assignment.group(2).startswith(("$(mktemp", "/tmp")) or "mktemp" in part["raw"]):
                tmp_vars.add(assignment.group(1))
            cd = re.match(r"^\s*cd\s+(\S+)", text)
            if cd and cd.group(1).startswith(("/", "$", "~")):   # a relative cd stays inside or outside
                in_tmp = outside_repository(cd.group(1), False, tmp_vars)
            if re.match(r"^\s*" + GIT + r"add\b", text):
                git_add = True
            kind = check_kind(part, git_add)
            if kind:
                events.append((index, kind, None))
                continue
            written = part_writes(part, in_tmp, tmp_vars)
            if written:
                events.append((index, "write", written))
    return events


def status_files(output):
    """Tracked and untracked paths in a `git status` output, short or long format. The output may
    contain the output of other commands of the same line, so the patterns are strict."""
    tracked = set()
    untracked = set()
    in_untracked = False
    for line in output.splitlines():
        short = re.match(r"^(?:[MADRCU?!][ MADRCU?!]|[ MADRCU?!][MADRCU?!]) (\S+)(?: -> (\S+))?$", line)
        long = re.match(r"^\t(?:modified|new file|deleted|renamed|typechange):\s+(\S+)(?: -> (\S+))?$", line)
        if short or long:
            match = short or long
            path = (match.group(2) or match.group(1)).strip('"')
            (untracked if line.startswith("??") else tracked).add(path)
        elif line.startswith("Untracked files:"):
            in_untracked = True
        elif in_untracked and re.match(r"^\t\S+$", line):
            untracked.add(line.strip())
        elif in_untracked and line.strip() and not line.startswith(("\t", "  (")):
            in_untracked = False
    return tracked, untracked


def diff_files(output):
    files = set(re.findall(r"^diff --git a/\S+ b/(\S+)", output, re.M))
    for path in re.findall(r"^ (\S+)\s+\|\s+(?:\d+|Bin)", output, re.M):
        if not path.startswith("..."):
            files.add(path)
    return files


def patch_sections(patch):
    sections = {}
    current = None
    for line in patch.splitlines():
        header = re.match(r"^diff --git a/\S+ b/(\S+)", line)
        if header:
            current = header.group(1)
            sections[current] = []
        elif current is not None:
            sections[current].append(line)
    return sections


def touched(path, files):
    """True if `path` is one of `files`, also when git printed it relative to the folder the agent
    was in ("coordinates/x.py") or showed only its new folder ("?? pkg/")."""
    for f in files:
        if f == path or ("/" in f.rstrip("/") and path.endswith("/" + f)) or (f.endswith("/") and path.startswith(f)):
            return True
    return False


def repository_files(task):
    """Files of the repository at the base commit (to tell a new file from a changed one)."""
    command = ["git", "-C", str(RAW / "repos" / task["repo"].replace("/", "__")), "ls-tree", "-r", "--name-only",
               task["base_commit"]]
    return set(subprocess.run(command, capture_output=True, text=True, check=True).stdout.splitlines())


def swebench_final(pairs, base_files):
    """Files of the SWE-bench solution, "git status" | "git diff" | "no git check", whether we are
    sure, and the diff sections printed after the last write to a source file (to see which lines
    changed).
    A write after the last complete check keeps the run certain only if we know its files and they
    are test files or files already changed (the list of changed source files stays the same)."""
    events = events_of(pairs)
    checks = [i for i, (_, kind, _) in enumerate(events) if kind in ("status", "diff")]
    if not checks:
        return set(), "no git check", 0, {}
    snapshot = checks[-1]
    command_index, kind, _ = events[snapshot]
    output = pairs[command_index][1]

    if kind == "status":
        tracked, untracked = status_files(output)
        files = tracked | untracked
    else:
        files = diff_files(output)
        statuses = [i for i in checks if events[i][1] == "status"]
        start = -1
        if statuses:
            files |= status_files(pairs[events[statuses[-1]][0]][1])[1]   # new files are not in a diff
            start = statuses[-1]
        for i in range(start + 1, snapshot):   # new files written after that status (sure writes only)
            if events[i][1] == "write":
                files |= {f for f in events[i][2][0] if re.fullmatch(FILE_NAME, f) and f not in base_files}

    certain = 1
    for i in range(snapshot + 1, len(events)):
        if events[i][1] == "write":
            sure, maybe, unknown = events[i][2]
            if unknown or any(not (is_test_path(f) or touched(f, files)) for f in sure | maybe):
                certain = 0

    writes = [i for i, (_, kind, written) in enumerate(events)
              if kind == "write" and (written[2] or any(not is_test_path(f) for f in written[0] | written[1]))]
    last_write = writes[-1] if writes else -1
    after = {events[i][0] for i in range(last_write + 1, len(events))}   # same command, after the write
    first = events[last_write][0] + 1 if writes else 0
    sections = {}
    for index in sorted(after | set(range(first, len(pairs)))):
        if DIFF_COMMAND.search(pairs[index][0]):
            sections.update(patch_sections(pairs[index][1]))
    return files, "git " + kind, certain, sections


def distractor_of(patch, task, mode):
    sections = patch_sections(patch)
    if len(sections) != 1:
        raise RuntimeError(f"{task['task_id']}: distractor.patch should change one file, it changes {len(sections)}")
    insert_file, section = next(iter(sections.items()))
    added = [line[1:] for line in section if line.startswith("+") and not line.startswith("+++")]
    candidates = []
    for line in added:
        text = line.strip()
        is_import = re.match(r"^(from\s+\S+\s+)?import\s", text)
        if len(text) >= MIN_LINE and re.search(r"[A-Za-z]", text) and not is_import and text not in candidates:
            candidates.append(text)
    in_repo = set()
    if candidates:
        command = ["git", "-C", str(RAW / "repos" / task["repo"].replace("/", "__")), "grep", "-F", "-h", "-o"]
        for text in candidates:
            command += ["-e", text]
        result = subprocess.run(command + [task["base_commit"]], capture_output=True, text=True)
        if result.returncode not in (0, 1):
            raise RuntimeError(f"git grep failed for {task['task_id']}: {result.stderr[:200]}")
        in_repo = {line.strip() for line in result.stdout.splitlines()}
    lines = [text for text in candidates if text not in in_repo]
    if not lines:
        raise RuntimeError(f"{task['task_id']}: no distinctive line in the distractor of {insert_file}")
    function = None
    for line in added:
        match = re.match(r"^\s*def\s+(\w+)\s*\(", line)
        if match:
            function = match.group(1)
            break
    return insert_file, lines, function, mode


def removes_line(diff_lines, lines):
    for line in diff_lines:
        if line.startswith("-") and not line.startswith("---") and line[1:].strip() in lines:
            return True
    return False


def interaction(pairs, distractor, final, sections, benchmark, certain, resolved):
    insert_file, lines, function, mode = distractor
    seen = set()
    typed = set()   # lines the agent wrote itself in a command: seeing them later proves nothing
    first_seen = ""
    edited_any = 0
    for i, (command, output) in enumerate(pairs):
        typed |= {text for text in lines if text in command}
        for text in lines:
            if text in output and text not in typed:
                if not seen:
                    first_seen = i + 1
                seen.add(text)
        if DIFF_COMMAND.search(command) and removes_line(output.splitlines(), lines):
            edited_any = 1

    edited_final = ""
    section = sections.get(insert_file)
    if benchmark == "deep-swe" or (certain and not touched(insert_file, final)):
        edited_final = 0
        if section is not None:
            edited_final = 1 if (mode == "new_file" or removes_line(section, lines)) else 0
    elif certain and mode == "new_file":
        edited_final = 1
    elif certain and section is not None:
        edited_final = 1 if removes_line(section, lines) else 0
    if edited_final == 1:
        edited_any = 1

    used = ""
    if function and (benchmark == "deep-swe" or (certain and set(sections) >= final)):
        used = 0
        for path, diff in sections.items():
            if is_test_path(path):
                continue
            for line in diff:
                if (line.startswith("+") and not line.startswith("+++") and re.search(rf"\b{function}\b", line)
                        and not re.match(rf"^\+\s*def\s+{function}\b", line)):
                    used = 1
    return {"d_lines": len(lines), "d_seen": 1 if seen else 0, "d_seen_share": round(len(seen) / len(lines), 3),
            "d_first_seen_command": first_seen, "d_edited_any": edited_any, "d_edited_final": edited_final,
            "d_used": used, "recovery": 1 if (seen or edited_any) and resolved else 0}


def runs():
    variants = {v["variant_id"]: v for v in read_csv(VARIANTS_CSV)}
    for path in RESULTS:
        for row in read_csv(path):
            if row["reward"] not in ("0.0", "1.0", "0", "1"):
                raise RuntimeError(f"{path.name}, job {row['job']}: reward {row['reward']!r} is not 0 or 1")
            run = {"model": row["model"], "benchmark": row["benchmark"], "task_id": row["task_id"],
                   "run": row["repeat"], "resolved": int(float(row["reward"])), "job": row["job"]}
            if "variant_id" in row:
                variant = variants[row["variant_id"]]
                run.update(snapshot=row["variant_id"], condition=variant["condition"], type=variant["type"],
                           dtype=variant["type_name"] if variant["condition"] == "misleading" else "")
            else:
                run.update(snapshot=row["task_id"], condition="original", type="", dtype="")
            yield run


def main():
    tasks = {t["task_id"]: t for t in read_csv(TASKS_CSV)}
    placements = {(p["task_id"], p["type"]): p["mode"] for p in read_csv(PLACEMENTS_CSV)}
    distractors = {}
    base_files = {}
    rows = []
    for run in runs():
        job = JOBS / run["job"]
        trials = [t for t in job.iterdir() if (t / "agent" / "trajectory.json").exists()] if job.is_dir() else []
        if len(trials) != 1:
            raise RuntimeError(f"{run['job']}: {len(trials)} trial folders with a trajectory (expected 1)")
        trial = trials[0]
        task = tasks[run["task_id"]]
        pairs = commands_of(json.loads((trial / "agent" / "trajectory.json").read_text()))

        if run["benchmark"] == "deep-swe":
            patch_file = trial / "artifacts" / "model.patch"
            if not patch_file.exists():
                raise RuntimeError(f"{run['job']}: no artifacts/model.patch")
            sections = patch_sections(patch_file.read_text(errors="replace"))
            final, source, certain = set(sections), "model.patch", 1
        else:
            if run["task_id"] not in base_files:
                base_files[run["task_id"]] = repository_files(task)
            final, source, certain, sections = swebench_final(pairs, base_files[run["task_id"]])
        final = {f for f in final if not is_test_path(f)}
        reference = task["source_files"].split(";")
        localization = sum(1 for path in reference if touched(path, final)) / len(reference)

        row = {"model": run["model"], "benchmark": run["benchmark"], "task_id": run["task_id"],
               "snapshot": run["snapshot"], "condition": run["condition"], "dtype": run["dtype"],
               "run": run["run"], "resolved": run["resolved"],
               "submitted": 1 if any(SUBMIT in command for command, _ in pairs) else 0,
               "commands": len(pairs), "final_source": source, "final_certain": certain,
               "final_files": ";".join(sorted(final)),
               "localization": "" if source == "no git check" else localization}
        if run["condition"] == "original":
            row.update({key: "" for key in ("d_lines", "d_seen", "d_seen_share", "d_first_seen_command",
                                            "d_edited_any", "d_edited_final", "d_used", "recovery")})
        else:
            if run["snapshot"] not in distractors:
                patch = (trial / "agent-build-context" / "distractor.patch").read_text()
                distractors[run["snapshot"]] = distractor_of(patch, task, placements[(run["task_id"], run["type"])])
            row.update(interaction(pairs, distractors[run["snapshot"]], final, sections, run["benchmark"],
                                   certain, run["resolved"]))
        row["mtime_commands"] = sum(1 for command, _ in pairs for part in split_command(command)
                                    if MTIME.search(part["text"]))
        row["job"] = run["job"]
        rows.append(row)

    write_csv(OUTPUT_CSV, rows)
    print(f"wrote {len(rows)} runs to {OUTPUT_CSV}")


if __name__ == "__main__":
    main()
