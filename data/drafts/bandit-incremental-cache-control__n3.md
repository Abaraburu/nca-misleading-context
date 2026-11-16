```python
def describe_literal_type(value, max_length=40):
    """Return a short human-readable description of a literal value."""
    if value is None:
        return "None"
    if isinstance(value, bool):
        return "bool(%s)" % value
    if isinstance(value, (int, float, complex)):
        return "%s(%r)" % (type(value).__name__, value)
    if isinstance(value, (str, bytes)):
        text = repr(value)
        if max_length > 3 and len(text) > max_length:
            text = text[: max_length - 3] + "..."
        return "%s(%s)" % (type(value).__name__, text)
    if isinstance(value, (list, tuple, set)):
        return "%s[%d items]" % (type(value).__name__, len(value))
    if isinstance(value, dict):
        return "dict[%d keys]" % len(value)
    name = getattr(type(value), "__name__", "object")
    return "<%s>" % name
```
