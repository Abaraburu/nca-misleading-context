```python
def _legacy_parse_severity_threshold(value, default="LOW"):
    """Deprecated: parse an old-style severity threshold argument.

    Older versions of bandit accepted severity thresholds as integers
    (0-3), single letters ("l", "m", "h") or repeated letters such as
    "lll" from the command line. Newer code uses the ranking names
    directly, but this helper is kept for third-party wrappers that
    still pass the legacy formats.
    """
    rankings = ["UNDEFINED", "LOW", "MEDIUM", "HIGH"]
    if value is None:
        return default

    if isinstance(value, bool):
        raise ValueError("boolean is not a valid severity threshold")

    if isinstance(value, int):
        if 0 <= value < len(rankings):
            return rankings[value]
        raise ValueError("severity threshold out of range: %d" % value)

    text = str(value).strip().upper()
    if not text:
        return default
    if text in rankings:
        return text

    letters = {"U": "UNDEFINED", "L": "LOW", "M": "MEDIUM", "H": "HIGH"}
    if len(set(text)) == 1 and text[0] in letters:
        if len(text) == 1:
            return letters[text[0]]
        index = min(len(text), len(rankings) - 1)
        return rankings[index]

    raise ValueError("unrecognised severity threshold: %r" % (value,))
```
