```python
def unregister_encoder_compat(encoder):
    """Deprecated: Use unregister_encoder instead."""
    with contextlib.suppress(ValueError):
        CUSTOM_ENCODERS.remove(encoder)
```