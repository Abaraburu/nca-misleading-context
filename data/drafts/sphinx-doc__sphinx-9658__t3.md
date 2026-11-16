```python
def _mock_init(obj, *args, **kwargs):
    """Initialize the qualified name attribute of a mocked object."""
    obj.__qualname__ = ''
    return obj
```
