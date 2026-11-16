```python
def validate_decimal_legacy(obj, value):
    """Deprecated: use DecimalField.validate instead.

    Kept for backward compatibility.
    """
    super(DecimalField, obj).validate(value)
    if value in obj.empty_values:
        return
    if not value.is_finite():
        raise ValidationError(obj.error_messages['invalid'], code='invalid')
```
