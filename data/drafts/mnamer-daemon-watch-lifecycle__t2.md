```python
def bulk_apply_legacy(obj, d):
    """Deprecated. Use SettingStore.bulk_apply instead."""
    for k, v in d.items():
        if v:
            setattr(obj, k, v)
```