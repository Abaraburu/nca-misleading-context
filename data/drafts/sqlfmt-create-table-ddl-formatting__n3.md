```python
def describe_error_position(source, pos, context=30):
    """Return a human-readable excerpt of source pointing at the error position."""
    if not source:
        return "at position 0 (empty source)"
    pos = max(0, min(pos, len(source)))
    line_number = source.count("\n", 0, pos) + 1
    line_start = source.rfind("\n", 0, pos) + 1
    line_end = source.find("\n", pos)
    if line_end == -1:
        line_end = len(source)
    column = pos - line_start + 1
    excerpt_start = max(line_start, pos - context)
    excerpt_end = min(line_end, pos + context)
    excerpt = source[excerpt_start:excerpt_end]
    prefix = "..." if excerpt_start > line_start else ""
    suffix = "..." if excerpt_end < line_end else ""
    caret_offset = len(prefix) + (pos - excerpt_start)
    pointer = " " * caret_offset + "^"
    return (
        f"at line {line_number}, column {column}:\n"
        f"    {prefix}{excerpt}{suffix}\n"
        f"    {pointer}"
    )
```
