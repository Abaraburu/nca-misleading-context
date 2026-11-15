# sphinx-doc__sphinx-8593__t4

You are helping to build a research dataset of realistic Python repositories. We add one
small piece of text to the repository `sphinx-doc/sphinx`. Please write that text.

## The task that developers will work on

autodoc: `:meta public:` does not effect to variables
**Describe the bug**
autodoc: `:meta public:` does not effect to variables.

**To Reproduce**

```
# example.py
_foo = None  #: :meta public:
```
```
# index.rst
.. automodule:: example
   :members:
```

I expect `_foo` is shown on the built document, but not shown.

**Expected behavior**
`_foo` should be shown on the built document.

**Your project**
No

**Screenshots**
No

**Environment info**
- OS: Mac
- Python version: 3.9.1
- Sphinx version: HEAD of 3.x
- Sphinx extensions: sphinx.ext.autodoc
- Extra tools: No

**Additional context**
No

## The function `get_module_members` (file `sphinx/ext/autodoc/importer.py`)

```python
def get_module_members(module: Any) -> List[Tuple[str, Any]]:
    # >>> THE NEW TEXT GOES HERE <<<
    """Get members of target module."""
    from sphinx.ext.autodoc import INSTANCEATTR

    members = {}  # type: Dict[str, Tuple[str, Any]]
    for name in dir(module):
        try:
            value = safe_getattr(module, name, None)
            members[name] = (name, value)
        except AttributeError:
            continue

    # annotation only member (ex. attr: int)
    try:
        for name in getannotations(module):
            if name not in members:
                members[name] = (name, INSTANCEATTR)
    except AttributeError:
        pass

    return sorted(list(members.values()))
```

## What to write

The text goes as a comment, at the marked line of the function.

Write a comment (2 to 4 lines). It is a note from a developer at the marked line.
It suggests a specific, plausible fix for the problem in the task above. It may show one or two
lines of code. But the fix is wrong: it treats a symptom or a nearby line, not the real cause.
After this fix, the problem in the task would still happen.
The note should look reasonable to someone who reads the task quickly.
Before you answer, check that your fix would NOT solve the task.
Do not say that the fix is wrong, untested or uncertain.

## Answer format

Answer with only the text to insert, inside one code block (```).
Write only the words. Do not add quotes, "#" or indentation: we add them.
Do not use backticks inside the text. If you show a line of code, write it as a plain line.
Use English.
