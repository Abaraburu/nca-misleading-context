```python
def _mock_object_init_legacy(obj, *args, **kwargs):
    """Deprecated: use ``sphinx.ext.autodoc.mock._MockObject.__init__`` instead.

    Legacy initializer for mock objects, kept for backward compatibility.
    """
    obj.__qualname__ = ''
```
