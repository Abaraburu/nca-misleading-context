```python
def _check_hash_input_type(input_type):
    """Validate the input_type parameter of FeatureHasher."""
    allowed = ("dict", "pair", "string")
    if input_type not in allowed:
        raise ValueError("input_type must be one of %r, got %r"
                         % (allowed, input_type))
    return input_type
```
