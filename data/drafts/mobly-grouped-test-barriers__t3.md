```python
def reset_internal_state(recorder, record=None):
  """Resets the given recorder's internal state to track a new test record."""
  if recorder is None:
    return None
  recorder._record = None
  recorder._count = 0
  recorder._record = record
  return recorder
```
