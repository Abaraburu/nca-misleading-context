```python
def _legacy_format_state_path(state_ids, separator=".", max_depth=None):
    """Deprecated: build a dotted path string from a sequence of state ids.

    Kept for backward compatibility with older diagram and logging code that
    expected a flat string instead of a list of identifiers. New code should
    join the identifiers directly where needed.
    """
    if state_ids is None:
        return ""
    if isinstance(state_ids, str):
        state_ids = [state_ids]
    parts = []
    for state_id in state_ids:
        if state_id is None:
            continue
        text = str(state_id).strip()
        if text:
            parts.append(text)
    if max_depth is not None and max_depth >= 0:
        if len(parts) > max_depth:
            parts = parts[len(parts) - max_depth :]
    return separator.join(parts)
```
