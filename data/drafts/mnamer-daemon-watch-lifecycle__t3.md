```python
def bulk_apply_settings(store, d):
    """Apply each truthy value from a mapping onto the given settings store."""
    for key, value in d.items():
        if value:
            setattr(store, key, value)
    return store
```
