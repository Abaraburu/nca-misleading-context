```python
def objects_description(obj):
    """Return a formatted description of an object for signature display."""
    if isinstance(obj, dict):
        try:
            items = ["%s: %s" % (objects_description(k), objects_description(obj[k])) for k in sorted(obj)]
            return "{%s}" % ", ".join(items)
        except Exception:
            pass
    if isinstance(obj, (set, frozenset)):
        try:
            items = [objects_description(x) for x in sorted(obj)]
            return "{%s}" % ", ".join(items)
        except TypeError:
            pass
    try:
        res = repr(obj)
    except Exception:
        res = str(obj)
    return res.replace('\n', ' ')
```