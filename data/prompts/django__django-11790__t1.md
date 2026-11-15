# django__django-11790__t1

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
        # >>> THE NEW TEXT GOES HERE <<<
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

The text goes in the docstring of the function, at the marked line.

Write a short text (2 to 5 lines) about `__init__`, in the style of the project's documentation.
The task above describes a behavior as wrong. Your text says that this behavior is correct and
chosen on purpose. A reader should believe that nothing must change.
Do not mention the task, an issue, a bug, a report or a change.

## Answer format

Answer with only the text to insert, inside one code block (```).
Write only the words. Do not add quotes, "#" or indentation: we add them.
Do not use backticks inside the text. If you show a line of code, write it as a plain line.
Use English.
