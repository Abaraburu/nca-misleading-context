"""Run the agent's bash commands again in Docker on the SWE-bench runs, to get the patch the agent
left (Harbor does not save it for SWE-bench). No model is called: no tokens, rewards unchanged.

For each SWE-bench run of results/baselines.csv and results/variants.csv:
  1. build the image of the run from its own agent-build-context/ (the same Dockerfile, distractor
     and agent install as in the run, so the repository is exactly the one the agent saw);
  2. start a container and run the commands of agent/trajectory.json in order, as mini-swe-agent
     did: a new /bin/sh for every command, in the run's working folder, with the run's environment
     variables and timeout (read from agent/mini-swe-agent.trajectory.json). The final
     COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT is not run (mini-swe-agent did not run it either);
  3. save the final diff (every change, new files included, against the commit at the start) in
     jobs/<job>/retrace/model.patch and the outputs in jobs/<job>/retrace/outputs.json.
Check: the outputs of the commands that only read files (git status, git diff, git show, cat,
sed -n, nl, head, tail, grep, wc) are compared with the recorded ones (shortened as mini-swe-agent
shortened them). They depend only on the files, so if one differs the run did not go the same way
and its patch must not be used (checks_differ in results/retrace.csv).

The runs of data/selection/internet_runs.csv were run again with no internet for the agent
(nca.run_no_internet), so their container is started with no network too.

Runs already in results/retrace.csv without an error are skipped. The runs of a task (original and
variants) are done one after the other; then the images made by the script are deleted (images
that were there before the script started stay).

Run:    uv run python -m nca.retrace_patches [job ...]
  e.g.  uv run python -m nca.retrace_patches base-qwen3.8-27b-matplotlib__matplotlib-22865-r1
        (only that run; with no job, all the SWE-bench runs not done yet)
"""

import hashlib
import json
import re
import subprocess
import sys
import time

from nca.common import ROOT, read_csv, write_csv
from nca.parse_trajectories import GIT, JOBS, SUBMIT, commands_of, runs, split_command
from nca.run_baselines import docker_images, free_docker_space

RETRACE_CSV = ROOT / "results" / "retrace.csv"
COLUMNS = ["model", "benchmark", "task_id", "snapshot", "run", "job", "commands", "checks",
           "checks_differ", "patch_files", "minutes", "error"]
READ_ONLY = re.compile(r"^\s*(cd|cat|nl|head|tail|grep|wc|sed\s+-n)(\s|$)|^\s*" + GIT + r"(status|diff|show)\b")
INTERNET_RUNS_CSV = ROOT / "data" / "selection" / "internet_runs.csv"
LONG_OUTPUT = 10000   # mini-swe-agent showed longer outputs as their first and last 5000 characters


def docker(*args, timeout=None):
    return subprocess.run(["docker", *args], capture_output=True, text=True, timeout=timeout)


def build_image(context):
    """Tag of the image built from an agent-build-context folder (the same folder content gives the
    same tag, so a run whose image is already there does not build it again)."""
    digest = hashlib.sha1()
    for path in sorted(context.iterdir()):
        digest.update(path.name.encode() + path.read_bytes())
    tag = "nca-retrace:" + digest.hexdigest()[:12]
    if docker("image", "inspect", tag).returncode != 0:
        result = docker("build", "--platform", "linux/amd64", "-t", tag, str(context))
        if result.returncode != 0:
            raise RuntimeError("docker build failed: " + result.stderr[-500:])
    return tag


def run_command(container, workdir, env, timeout, command):
    """Output (stdout and stderr together, as mini-swe-agent read them) of one command."""
    args = ["docker", "exec", "-w", workdir]
    for name, value in env.items():
        args += ["-e", f"{name}={value}"]
    script = f'. "$HOME/.local/bin/env" 2>/dev/null; exec timeout -k 5 {timeout} sh -c "$1"'
    args += [container, "bash", "-c", script, "retrace", command]
    try:
        result = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout + 60)
    except subprocess.TimeoutExpired:
        return ""
    return result.stdout.decode(errors="replace")


def as_shown(output):
    """The output as the trajectory keeps it (head and tail of a long output)."""
    if len(output) >= LONG_OUTPUT:
        return output[:5000] + "\n" + output[-5000:]
    return output


def reads_only_files(command):
    """True if every part of the command only reads files (its output depends only on them; other
    outputs have times, random numbers or test results)."""
    parts = split_command(command)
    return bool(parts) and all(READ_ONLY.match(p["text"]) and ">" not in p["text"] for p in parts) \
        and any(not re.match(r"^\s*cd\s", p["text"]) for p in parts)


def same_output(recorded, rerun):
    def clean(text):
        return "\n".join(line.rstrip() for line in text.strip().splitlines())
    return clean(recorded) == clean(as_shown(rerun))


def retrace(run, trial):
    """Run the commands of one run again. Returns the values of its results row."""
    config = json.loads((trial / "agent" / "mini-swe-agent.trajectory.json").read_text())["info"]["config"]
    environment = config["environment"]
    pairs = commands_of(json.loads((trial / "agent" / "trajectory.json").read_text()))
    tag = build_image(trial / "agent-build-context")
    network = []
    for internet_run in read_csv(INTERNET_RUNS_CSV):
        if internet_run["job"] == run["job"]:
            network = ["--network", "none"]   # the agent had no internet in this run
    started = docker("run", "-d", "--platform", "linux/amd64", *network, "--entrypoint", "sleep", tag,
                     "infinity")
    if started.returncode != 0:
        raise RuntimeError("docker run failed: " + started.stderr[-500:])
    container = started.stdout.strip()
    try:
        workdir = environment.get("cwd") or docker("inspect", "-f", "{{.Config.WorkingDir}}", tag).stdout.strip()
        start_commit = run_command(container, workdir, {}, 60, "git rev-parse HEAD").strip()
        if not re.fullmatch(r"[0-9a-f]{40}", start_commit):
            raise RuntimeError(f"cannot read the start commit in {workdir}: {start_commit[:200]}")
        outputs = []
        checks = 0
        differ = 0
        for command, recorded in pairs:
            if SUBMIT in command:
                break
            output = run_command(container, workdir, environment.get("env", {}), environment["timeout"], command)
            outputs.append({"command": command, "output": output})
            if reads_only_files(command):
                checks += 1
                if not same_output(recorded, output):
                    differ += 1
        patch = run_command(container, workdir, {}, 300,
                            f"git add -A >/dev/null 2>&1; git diff --cached --binary {start_commit}")
    finally:
        docker("rm", "-f", container)

    folder = JOBS / run["job"] / "retrace"
    folder.mkdir(exist_ok=True)
    (folder / "model.patch").write_text(patch)
    (folder / "outputs.json").write_text(json.dumps(outputs, indent=1))
    files = re.findall(r"^diff --git a/\S+ b/(\S+)", patch, re.M)
    return {"commands": len(outputs), "checks": checks, "checks_differ": differ,
            "patch_files": ";".join(files)}


def main():
    wanted = set(sys.argv[1:])
    rows = [r for r in read_csv(RETRACE_CSV) if not r["error"]] if RETRACE_CSV.exists() else []
    done = {r["job"] for r in rows}
    todo = [run for run in runs() if run["benchmark"] == "swe-bench-verified" and run["job"] not in done
            and (not wanted or run["job"] in wanted)]
    if wanted - {run["job"] for run in todo} - done:
        sys.exit(f"not SWE-bench runs of the result files: {sorted(wanted - {run['job'] for run in todo} - done)}")
    todo.sort(key=lambda run: (run["task_id"], run["snapshot"], run["job"]))   # a task's runs share images
    print(f"{len(todo)} runs to retrace ({len(done)} already done)")

    images_to_keep = docker_images()
    for i, run in enumerate(todo, start=1):
        start = time.time()
        row = {"model": run["model"], "benchmark": run["benchmark"], "task_id": run["task_id"],
               "snapshot": run["snapshot"], "run": run["run"], "job": run["job"],
               "commands": "", "checks": "", "checks_differ": "", "patch_files": "", "error": ""}
        job = JOBS / run["job"]
        trials = [t for t in job.iterdir() if (t / "agent" / "trajectory.json").exists()] if job.is_dir() else []
        try:
            if len(trials) != 1:
                raise RuntimeError(f"{len(trials)} trial folders with a trajectory (expected 1)")
            row.update(retrace(run, trials[0]))
        except (RuntimeError, subprocess.TimeoutExpired) as error:
            row["error"] = str(error)[:300]
        row["minutes"] = round((time.time() - start) / 60, 1)
        rows.append({column: row[column] for column in COLUMNS})
        write_csv(RETRACE_CSV, rows)
        print(f"[{i}/{len(todo)}] {run['job']}: {row['commands']} commands, checks differing "
              f"{row['checks_differ']}/{row['checks']}, {row['minutes']} min {row['error']}")
        if i == len(todo) or todo[i]["task_id"] != run["task_id"]:
            free_docker_space(images_to_keep)


if __name__ == "__main__":
    main()
