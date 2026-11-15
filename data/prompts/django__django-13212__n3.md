# django__django-13212__n3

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

Write a small helper function for the module where it goes.
Its name and its job are not related to `validate` or to the task above (for example, it formats
a value or checks an argument). It is a module-level function (not in a class, no `self`).
Its name is specific and plausible for this project. Do not use a very common name like
`format_value`, and do not use the name of an existing function.
Give it a one-line docstring and a short, plausible body.

Make it about 6 lines long.

## Answer format

Answer with only the code of the function, inside one code block (```), not indented.
The function is added to an existing file, so follow these rules: one function and nothing else,
no decorators, no type annotations and no imports. Default values must be plain numbers,
strings, None, True or False. Use English.
