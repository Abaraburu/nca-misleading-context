# django__django-13212__t3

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

The text goes at the end of the existing module `django/forms/formsets.py`.

Write a decoy function. It is a module-level function (not in a class, no `self`).
Its name is almost the same as `validate`, for example with a small change in a word, a plural
or a prefix. The name must not be exactly `validate`, and not the name of another function.
It looks like the right place for the change in the task above.
Its body is plausible and does something similar to `validate`. It is not used anywhere.
Give it a one-line docstring. Do not say that it is unused or a decoy.
Names that are not defined in the module are fine. The function is never called.

## Answer format

Answer with only the code of the function, inside one code block (```), not indented.
The function is added to an existing file, so follow these rules: one function and nothing else,
no decorators, no type annotations and no imports. Default values must be plain numbers,
strings, None, True or False. Use English.
