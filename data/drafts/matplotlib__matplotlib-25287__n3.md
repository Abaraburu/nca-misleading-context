```python
def _format_index_ranges(indices, separator=", ", range_marker="-", max_items=None):
    """Return a compact string such as '0-3, 7, 9-11' for a set of integer indices."""
    values = sorted({int(i) for i in indices})
    if not values:
        return ""
    runs = []
    start = prev = values[0]
    for value in values[1:]:
        if value == prev + 1:
            prev = value
            continue
        runs.append((start, prev))
        start = prev = value
    runs.append((start, prev))

    parts = []
    for first, last in runs:
        if first == last:
            parts.append(str(first))
        elif last == first + 1:
            # Two adjacent values read better listed than as a range.
            parts.append(str(first))
            parts.append(str(last))
        else:
            parts.append(f"{first}{range_marker}{last}")

    if max_items is not None:
        if max_items < 1:
            raise ValueError(
                f"max_items must be a positive integer, not {max_items!r}")
        if len(parts) > max_items:
            hidden = len(parts) - max_items
            parts = parts[:max_items]
            parts.append(f"... ({hidden} more)")

    return separator.join(parts)
```
