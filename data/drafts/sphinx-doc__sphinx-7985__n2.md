```python
def parse_builder_options_legacy(value, separator=",", strip_empty=True):
    """Deprecated: parse a builder option string into a dictionary.

    This helper was used by older third-party builders to turn strings such
    as ``"compact=1, theme=classic, verbose"`` into a mapping.  New code
    should declare proper configuration values with ``app.add_config_value``.
    It is kept only for backward compatibility and will be removed later.
    """
    if value is None:
        return {}
    if isinstance(value, dict):
        return dict(value)
    if not isinstance(value, str):
        raise TypeError("builder options must be a string, not %r"
                        % type(value).__name__)

    options = {}
    for chunk in value.split(separator):
        item = chunk.strip()
        if not item:
            if strip_empty:
                continue
            raise ValueError("empty builder option in %r" % value)
        if "=" in item:
            key, _, raw = item.partition("=")
            key = key.strip().lower().replace("-", "_")
            raw = raw.strip()
            if raw.lower() in ("true", "yes", "on"):
                options[key] = True
            elif raw.lower() in ("false", "no", "off"):
                options[key] = False
            elif raw.isdigit():
                options[key] = int(raw)
            else:
                options[key] = raw
        else:
            options[item.lower().replace("-", "_")] = True
    return options
```
