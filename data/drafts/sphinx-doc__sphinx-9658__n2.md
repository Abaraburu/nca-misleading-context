```python
def clean_docstring_legacy(docstring, strip_indent=True):
    """Deprecated: Clean whitespace and indentation from docstrings."""
    if not docstring:
        return ""
    lines = docstring.expandtabs().splitlines()
    return "\n".join(line.strip() if strip_indent else line for line in lines)
```
