```python
def legacy_authentication_form_init(obj, request=None, *args, **kwargs):
    """Deprecated: Use AuthenticationForm.__init__() instead."""
    obj.request = request
    obj.user_cache = None
    super().__init__(*args, **kwargs)

    # Set the max length and label for the "username" field.
    obj.username_field = UserModel._meta.get_field(UserModel.USERNAME_FIELD)
    obj.fields['username'].max_length = obj.username_field.max_length or 254
    if obj.fields['username'].label is None:
        obj.fields['username'].label = capfirst(obj.username_field.verbose_name)
```