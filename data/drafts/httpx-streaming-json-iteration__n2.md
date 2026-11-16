```python
def _legacy_timeout_to_tuple(value, default=5.0):
    """
    Deprecated: pass an `httpx.Timeout` instance instead of a raw value.

    Converts an old-style timeout argument into a 4-tuple of
    (connect, read, write, pool) values, as accepted by older releases.
    """
    if value is None:
        return (None, None, None, None)
    if isinstance(value, bool):
        raise TypeError("Timeout values must be numbers or None, not bool.")
    if isinstance(value, (int, float)):
        if value < 0:
            raise ValueError("Timeout values must be non-negative.")
        return (float(value),) * 4
    if isinstance(value, (tuple, list)):
        if len(value) == 2:
            connect, read = value
            return (connect, read, default, default)
        if len(value) == 4:
            return tuple(value)
        raise ValueError("Timeout tuples must have either 2 or 4 elements.")
    raise TypeError("Unsupported timeout type: %r" % type(value).__name__)
```
