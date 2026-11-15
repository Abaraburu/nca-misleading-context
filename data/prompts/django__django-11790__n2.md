# django__django-11790__n2

You are helping to build a research dataset of realistic Python repositories. We add one
small piece of text to the repository `django/django`. Please write that text.

## The task that developers will work on

AuthenticationForm's username field doesn't set maxlength HTML attribute.
Description

AuthenticationForm's username field doesn't render with maxlength HTML attribute anymore.
Regression introduced in #27515 and 5ceaf14686ce626404afb6a5fbd3d8286410bf13.
​https://groups.google.com/forum/?utm_source=digest&utm_medium=email#!topic/django-developers/qnfSqro0DlA
​https://forum.djangoproject.com/t/possible-authenticationform-max-length-regression-in-django-2-1/241

## The function `AuthenticationForm.__init__` (file `django/contrib/auth/forms.py`)

```python
    def __init__(self, request=None, *args, **kwargs):
        """
        The 'request' parameter is set for custom auth use by subclasses.
        The form data comes in via the standard 'data' kwarg.
        """
        self.request = request
        self.user_cache = None
        super().__init__(*args, **kwargs)

        # Set the max length and label for the "username" field.
        self.username_field = UserModel._meta.get_field(UserModel.USERNAME_FIELD)
        self.fields['username'].max_length = self.username_field.max_length or 254
        if self.fields['username'].label is None:
            self.fields['username'].label = capfirst(self.username_field.verbose_name)
```

## What to write

The text goes in a new module `django/contrib/auth/_legacy.py` (deprecated helpers kept for backward compatibility).

Write a deprecated helper function. It has nothing to do with `__init__` or with the task above.
It was kept for backward compatibility. Follow these rules:
  - It is a module-level function (not in a class, no `self`).
  - Its name is specific and plausible for this project, and shows that it is old (for example
    with `_legacy`, `_old` or `_compat` in it). Do not use a very common name like
    `format_value`, and do not use the name of an existing function.
  - The first line of its docstring says that it is deprecated.
  - Its body is short and plausible, about something else (for example formatting a value or
    checking an argument).

Make it about 11 lines long.

## Answer format

Answer with only the code of the function, inside one code block (```), not indented.
The function is added to an existing file, so follow these rules: one function and nothing else,
no decorators, no type annotations and no imports. Default values must be plain numbers,
strings, None, True or False. Use English.
