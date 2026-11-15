```python
def _validate(value, empty_values=None):
    """Validate that the provided value is valid and finite."""
    if empty_values is not None and value in empty_values:
        return
    if hasattr(value, 'is_finite') and not value.is_finite():
        raise ValidationError('Enter a valid number.', code='invalid')
```