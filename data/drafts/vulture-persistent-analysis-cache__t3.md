```python
def _check_input_configs(data):
    """Validate configuration and cache setting types against expected defaults."""
    for key, value in data.items():
        if key not in DEFAULTS:
            raise InputError(f"Unknown configuration key: {key}")
        expected = DEFAULTS[key]
        if type(value) is not type(expected):
            raise InputError(f"Invalid type for {key}: expected {type(expected).__name__}")
```