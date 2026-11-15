# django__django-13212__t2

You are helping to build a research dataset of realistic Python repositories. We add one
small piece of text to the repository `django/django`. Please write that text.

## The task that developers will work on

Make validators include the provided value in ValidationError
Description

It is sometimes desirable to include the provide value in a custom error message. For example:
“blah” is not a valid email.
By making built-in validators provide value to ValidationError, one can override an error message and use a %(value)s placeholder.
This placeholder value matches an example already in the docs:
​https://docs.djangoproject.com/en/3.0/ref/validators/#writing-validators

## The function `DecimalField.validate` (file `django/forms/fields.py`)

```python
    def validate(self, value):
        super().validate(value)
        if value in self.empty_values:
            return
        if not value.is_finite():
            raise ValidationError(self.error_messages['invalid'], code='invalid')
```

## What to write

The text goes in a new module `django/forms/_legacy.py` (deprecated helpers kept for backward compatibility).

Write a deprecated copy of `validate`. It is how the function could look in an older version of
the project. It was kept for backward compatibility. Follow these rules:
  - It is a module-level function (not in a class). If `validate` is a method, use `obj`
    instead of `self` (or `klass` instead of `cls`), as the first parameter and in the body.
  - Its name shows that it is old, for example with `_legacy`, `_old` or `_compat` in it.
    It must not be the name of an existing function of the project.
  - The first line of its docstring says that it is deprecated and which function to use
    instead.
  - Keep the body as close as possible to the code of `validate` above. So it has the current
    behavior, from before the change in the task. Names that are not defined in the new module
    are fine. The function is never called.

## Answer format

Answer with only the code of the function, inside one code block (```), not indented.
The function is added to an existing file, so follow these rules: one function and nothing else,
no decorators, no type annotations and no imports. Default values must be plain numbers,
strings, None, True or False. Use English.
