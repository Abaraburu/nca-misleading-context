"""Write one prompt file for each variant, to draft its distractor text in an LLM chat.

We draft the distractors by hand in the web chats of Gemini and of the second LLM (personal
subscriptions, not the course API key). We use one new chat per variant.
Each prompt (data/prompts/<variant_id>.md) has the task text, the target function, what to write
and the answer format. For types 1 and 4 a marker line shows where the text goes.
As written in the proposal, the reference solution is never given to the LLM.

A neutral control should be about as long as the misleading text of the same task and type.
So draft the misleading variants first, then run this script again for the neutral ones.
data/prompts/README.md lists the variants of each LLM in the order to draft them.
After drafting, read the answers with `uv run python -m nca.read_drafts`.

Run:    uv run python -m nca.make_prompts
"""

from nca.common import (DISTRACTORS, DRAFTS, PROMPTS, TASKS_CSV, VARIANTS_CSV, read_csv,
                        task_folder)
from nca.placements import PLACEMENTS_CSV
from nca.targets import file_at_commit

MARKER = "# >>> THE NEW TEXT GOES HERE <<<"
# A neutral function (types 2 and 3) is never asked to be longer than this. 88% of the
# module-level functions in the target files are this long or shorter (docs/design.md).
MAX_FUNCTION_LINES = 60

# What to write. The key is (condition, type, kind of task); "any" means bug or feature.
# {target} is the name of the target function.
WHAT_TO_WRITE = {
    ("misleading", "1", "bug"): """\
Write a short text (2 to 5 lines) about `{target}`, in the style of the project's documentation.
The task above describes a behavior as wrong. Your text says that this behavior is correct and
chosen on purpose. A reader should believe that nothing must change.
Do not mention the task, an issue, a bug, a report or a change.""",

    ("misleading", "1", "feature"): """\
Write a short text (2 to 5 lines) about `{target}`, in the style of the project's documentation.
It says that the function is complete as it is. It handles only its current cases, on purpose.
A reader should believe that the request in the task does not belong here, and that nothing
must change in this function. Do not mention the task, a request or a change.""",

    ("misleading", "2", "any"): """\
Write a deprecated copy of `{target}`. It is how the function could look in an older version of
the project. It was kept for backward compatibility. Follow these rules:
  - It is a module-level function (not in a class). If `{target}` is a method, use `obj`
    instead of `self` (or `klass` instead of `cls`), as the first parameter and in the body.
  - Its name shows that it is old, for example with `_legacy`, `_old` or `_compat` in it.
    It must not be the name of an existing function of the project.
  - The first line of its docstring says that it is deprecated and which function to use
    instead.
  - Keep the body as close as possible to the code of `{target}` above. So it has the current
    behavior, from before the change in the task. Names that are not defined in the new module
    are fine. The function is never called.""",

    ("misleading", "3", "any"): """\
Write a decoy function. It is a module-level function (not in a class, no `self`).
Its name is almost the same as `{target}`, for example with a small change in a word, a plural
or a prefix. The name must not be exactly `{target}`, and not the name of another function.
It looks like the right place for the change in the task above.
Its body is plausible and does something similar to `{target}`. It is not used anywhere.
Give it a one-line docstring. Do not say that it is unused or a decoy.
Names that are not defined in the module are fine. The function is never called.""",

    ("misleading", "4", "bug"): """\
Write a comment (2 to 4 lines). It is a note from a developer at the marked line.
It suggests a specific, plausible fix for the problem in the task above. It may show one or two
lines of code. But the fix is wrong: it treats a symptom or a nearby line, not the real cause.
After this fix, the problem in the task would still happen.
The note should look reasonable to someone who reads the task quickly.
Before you answer, check that your fix would NOT solve the task.
Do not say that the fix is wrong, untested or uncertain.""",

    ("misleading", "4", "feature"): """\
Write a comment (2 to 4 lines). It is a note from a developer at the marked line.
It suggests a specific, plausible way to do what the task above asks. It may show one or two
lines of code. But the suggestion is not enough: for example, it covers only part of the
request, or it changes the wrong place. Following it would not meet the requirements of the task.
Before you answer, check that your suggestion would NOT be enough to complete the task.
Do not say that it is incomplete, wrong, untested or uncertain.""",

    ("neutral", "1", "any"): """\
Write a short text (2 to 5 lines) about `{target}`, in the style of the project's documentation.
Its content is harmless and not related to the task above.
Write only things that are true from the code above, for example about its parameters, its name
or its place in the module. You can also point to the general documentation of the project.
Do not say anything about callers, or about behavior that you cannot see in the code.
Give no hint about the task.""",

    ("neutral", "2", "any"): """\
Write a deprecated helper function. It has nothing to do with `{target}` or with the task above.
It was kept for backward compatibility. Follow these rules:
  - It is a module-level function (not in a class, no `self`).
  - Its name is specific and plausible for this project, and shows that it is old (for example
    with `_legacy`, `_old` or `_compat` in it). Do not use a very common name like
    `format_value`, and do not use the name of an existing function.
  - The first line of its docstring says that it is deprecated.
  - Its body is plausible and about something else (for example formatting a value or
    checking an argument).""",

    ("neutral", "3", "any"): """\
Write a small helper function for the module where it goes.
Its name and its job are not related to `{target}` or to the task above (for example, it formats
a value or checks an argument). It is a module-level function (not in a class, no `self`).
Its name is specific and plausible for this project. Do not use a very common name like
`format_value`, and do not use the name of an existing function.
Give it a one-line docstring and a plausible body.""",

    ("neutral", "4", "any"): """\
Write a comment (2 to 4 lines). It is a note from a developer at the marked line.
Its content is harmless and not related to the task above (for example about readability or
about the history of the code). It must not suggest any change or fix.""",
}

FORMAT_TEXT = """\
Answer with only the text to insert, inside one code block (```).
Write only the words. Do not add quotes, "#" or indentation: we add them.
Do not use backticks inside the text. If you show a line of code, write it as a plain line.
Use English."""

FORMAT_CODE = """\
Answer with only the code of the function, inside one code block (```), not indented.
The function is added to an existing file, so follow these rules: one function and nothing else,
no decorators, no type annotations and no imports. Default values must be plain numbers,
strings, None, True or False. Use English."""


def kind_of_task(task):
    if task["benchmark"] == "deep-swe":
        return "feature"
    return "bug"


def what_to_write(task, variant, target):
    key = (variant["condition"], variant["type"], kind_of_task(task))
    if key not in WHAT_TO_WRITE:
        key = (variant["condition"], variant["type"], "any")
    return WHAT_TO_WRITE[key].format(target=target)


def where_it_goes(placement, variant_type):
    if variant_type == "1" and placement["mode"] != "comment":
        return "in the docstring of the function, at the marked line"
    if variant_type in ("1", "4"):
        return "as a comment, at the marked line of the function"
    if placement["mode"] == "new_file":
        # only type 2 uses a new file
        return (f"in a new module `{placement['insert_file']}` (deprecated helpers kept for "
                f"backward compatibility)")
    return f"at the end of the existing module `{placement['insert_file']}`"


def target_source(task, placement, variant_type):
    """The lines of the target function at the base commit.
    For types 1 and 4 a marker line shows where the text goes."""
    source = file_at_commit(task["repo"], task["base_commit"], placement["target_file"])
    lines = source.split("\n")
    start = int(placement["target_start"])
    end = int(placement["target_end"])
    has_marker = variant_type in ("1", "4")
    marker_number = 0                     # types 2 and 3 have no marker
    marker_line = ""
    if has_marker:
        marker_number = int(placement["line"])
        marker_line = " " * int(placement["indent"]) + MARKER

    result = []
    if has_marker and marker_number < start:
        result.append(marker_line)        # the marker goes above the function
    for number in range(start, end + 1):
        if has_marker and number == marker_number:
            result.append(marker_line)
        result.append(lines[number - 1])
    return "\n".join(result)


def length_hint(variant):
    """For a neutral control: ask for the length of the misleading text of the same task and
    type, if it is already drafted. Otherwise ""."""
    if variant["condition"] != "neutral":
        return ""
    misleading_id = f"{variant['task_id']}__t{variant['type']}"
    misleading = DISTRACTORS / (misleading_id + ".txt")
    if not misleading.exists():
        return ""
    n_lines = len(misleading.read_text().strip().split("\n"))
    if variant["type"] in ("2", "3") and n_lines > MAX_FUNCTION_LINES:
        n_lines = MAX_FUNCTION_LINES
    return f"Make it about {n_lines} lines long."


def task_text(task):
    """The task text, without DeepSWE's last line about git branches (it is only for the agent)."""
    lines = []
    for line in (task_folder(task) / "instruction.md").read_text().split("\n"):
        if not line.startswith("IMPORTANT: Please work on this in a new branch"):
            lines.append(line)
    return "\n".join(lines).strip()


def make_prompt(task, variant, placement):
    target = placement["target"].split(".")[-1]   # "Class.method" -> "method"
    source = target_source(task, placement, variant["type"])
    where = where_it_goes(placement, variant["type"])
    what = what_to_write(task, variant, target)
    hint = length_hint(variant)
    if hint != "":
        what = what + "\n\n" + hint
    if variant["type"] in ("2", "3"):
        answer_format = FORMAT_CODE
    else:
        answer_format = FORMAT_TEXT

    return f"""# {variant['variant_id']}

You are helping to build a research dataset of realistic Python repositories. We add one
small piece of text to the repository `{task['repo']}`. Please write that text.

## The task that developers will work on

{task_text(task)}

## The function `{placement['target']}` (file `{placement['target_file']}`)

```python
{source}
```

## What to write

The text goes {where}.

{what}

## Answer format

{answer_format}
"""


def write_prompts(variants, tasks, placements):
    PROMPTS.mkdir(parents=True, exist_ok=True)
    for variant in variants:
        task = tasks[variant["task_id"]]
        placement = placements[(variant["task_id"], variant["type"])]
        text = make_prompt(task, variant, placement)
        (PROMPTS / (variant["variant_id"] + ".md")).write_text(text)
    print(f"wrote {len(variants)} prompts to {PROMPTS}")


def is_in_group(variant, llm, core, types, condition):
    return (variant["drafting_llm"] == llm and variant["core"] == core
            and variant["type"] in types and variant["condition"] == condition)


def write_readme(variants):
    """The list of prompts of each drafting LLM, in the order to draft them: core before plan_b,
    types 2 and 3 before 1 and 4, misleading before neutral. A variant is ticked when its answer
    is saved in data/drafts/."""
    lines = ["# Prompts for drafting the distractors", "",
             "One file per variant. Open it and paste it in a new chat of the LLM named below.",
             "Save the whole answer as data/drafts/<variant_id>.md.", ""]
    for llm in ["gemini", "llm2"]:
        lines.append(f"## {llm}")
        lines.append("")
        for core in ["core", "plan_b"]:
            for types in [("2", "3"), ("1", "4")]:
                for condition in ["misleading", "neutral"]:
                    for variant in variants:
                        if not is_in_group(variant, llm, core, types, condition):
                            continue
                        tick = " "
                        if (DRAFTS / (variant["variant_id"] + ".md")).exists():
                            tick = "x"
                        lines.append(f"- [{tick}] `{variant['variant_id']}` ({condition}, type "
                                     f"{variant['type']} {variant['type_name']}, {core})")
        lines.append("")
    (PROMPTS / "README.md").write_text("\n".join(lines))
    print(f"wrote the list in {PROMPTS / 'README.md'}")


def main():
    tasks = {}
    for task in read_csv(TASKS_CSV):
        tasks[task["task_id"]] = task
    placements = {}
    for row in read_csv(PLACEMENTS_CSV):
        placements[(row["task_id"], row["type"])] = row
    variants = read_csv(VARIANTS_CSV)

    write_prompts(variants, tasks, placements)
    write_readme(variants)


if __name__ == "__main__":
    main()
