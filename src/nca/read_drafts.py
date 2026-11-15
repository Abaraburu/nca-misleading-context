"""Read the answers of the drafting LLMs and write the distractor texts.

Each answer is saved in data/drafts/<variant_id>.md. We take the text of the first code block
and write it to data/distractors/<variant_id>.txt. The builder (nca.build_variants) uses it.
For types 1 and 4 (a text), we remove quotes and "#" signs.
For types 2 and 3 (one function), we remove extra indentation and check the function.
Problems are printed. Then fix the answer by hand or draft it again.
All texts must still be reviewed by hand.

Run:    uv run python -m nca.read_drafts
"""

import ast
import textwrap

from nca.common import DISTRACTORS, DRAFTS, VARIANTS_CSV, read_csv


def first_code_block(answer):
    """The text inside the first ``` block of an answer, or the whole answer if there is none.
    A block that is not closed (an answer cut in the middle) goes until the end."""
    block = None
    for line in answer.split("\n"):
        if line.strip().startswith("```"):
            if block is None:
                block = []            # the opening line, for example "```python"
            else:
                return "\n".join(block)
        elif block is not None:
            block.append(line)
    if block is None:
        return answer
    return "\n".join(block)


def strip_quotes(text):
    """Remove triple quotes around the text."""
    text = textwrap.dedent(text).strip()
    for quotes in ['"""', "'''"]:
        if text.startswith(quotes) and text.endswith(quotes):
            text = text[len(quotes):-len(quotes)].strip()
    return text


def strip_hashes(text):
    """If all the lines are comments, remove the "#" at the start of each line."""
    lines = text.split("\n")
    for line in lines:
        if line.strip() != "" and not line.strip().startswith("#"):
            return text               # not a comment: keep it as it is

    new_lines = []
    for line in lines:
        line = line.strip()
        if line.startswith("# "):
            line = line[2:]
        elif line.startswith("#"):
            line = line[1:]
        new_lines.append(line)
    return "\n".join(new_lines).strip()


def check_text(text):
    """Types 1 and 4: return an error message, or "" if the text is fine."""
    if text == "":
        return "empty answer"
    if "```" in text:
        return "backticks inside the text"
    return ""


def check_function(code, variant_type):
    """Types 2 and 3: return an error message, or "" if the function is fine."""
    try:
        tree = ast.parse(code)
    except SyntaxError as error:
        return f"not valid Python ({error.msg}, line {error.lineno})"
    if len(tree.body) != 1 or not isinstance(tree.body[0], (ast.FunctionDef, ast.AsyncFunctionDef)):
        return "the answer must be exactly one function"

    function = tree.body[0]
    if function.decorator_list:
        return "the function has decorators"
    if function.returns is not None:
        return "the function has a return annotation"
    for argument in function.args.args + function.args.kwonlyargs:
        if argument.annotation is not None:
            return "the function has type annotations"
    if function.args.args and function.args.args[0].arg in ("self", "cls"):
        return "the first parameter is self or cls"
    for node in ast.walk(function):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            return "the function has imports"

    docstring = ast.get_docstring(function)
    if not docstring:
        return "the function has no docstring"
    if variant_type == "2" and "deprecat" not in docstring.lower():
        return "the docstring does not say that the function is deprecated"
    return ""


def make_text(answer, variant_type):
    """The distractor text of an answer, and an error message ("" if there is no problem)."""
    text = first_code_block(answer)
    if variant_type in ("1", "4"):
        text = strip_hashes(strip_quotes(text))
        return text, check_text(text)
    text = textwrap.dedent(text).strip()
    return text, check_function(text, variant_type)


def main():
    DISTRACTORS.mkdir(parents=True, exist_ok=True)
    done = 0
    problems = 0
    for variant in read_csv(VARIANTS_CSV):
        draft = DRAFTS / (variant["variant_id"] + ".md")
        if not draft.exists():
            continue
        text, problem = make_text(draft.read_text(), variant["type"])
        if problem != "":
            print(f"PROBLEM {variant['variant_id']}: {problem}")
            problems += 1
            continue
        (DISTRACTORS / (variant["variant_id"] + ".txt")).write_text(text + "\n")
        done += 1
    print(f"wrote {done} distractor text(s), {problems} with problems")


if __name__ == "__main__":
    main()
