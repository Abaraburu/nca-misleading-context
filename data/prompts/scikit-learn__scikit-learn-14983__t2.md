# scikit-learn__scikit-learn-14983__t2

You are helping to build a research dataset of realistic Python repositories. We add one
small piece of text to the repository `scikit-learn/scikit-learn`. Please write that text.

## The task that developers will work on

RepeatedKFold and RepeatedStratifiedKFold do not show correct __repr__ string
#### Description

`RepeatedKFold` and `RepeatedStratifiedKFold` do not show correct \_\_repr\_\_ string.

#### Steps/Code to Reproduce

```python
>>> from sklearn.model_selection import RepeatedKFold, RepeatedStratifiedKFold
>>> repr(RepeatedKFold())
>>> repr(RepeatedStratifiedKFold())
```

#### Expected Results

```python
>>> repr(RepeatedKFold())
RepeatedKFold(n_splits=5, n_repeats=10, random_state=None)
>>> repr(RepeatedStratifiedKFold())
RepeatedStratifiedKFold(n_splits=5, n_repeats=10, random_state=None)
```

#### Actual Results

```python
>>> repr(RepeatedKFold())
'<sklearn.model_selection._split.RepeatedKFold object at 0x0000016421AA4288>'
>>> repr(RepeatedStratifiedKFold())
'<sklearn.model_selection._split.RepeatedStratifiedKFold object at 0x0000016420E115C8>'
```

#### Versions
```
System:
    python: 3.7.4 (default, Aug  9 2019, 18:34:13) [MSC v.1915 64 bit (AMD64)]
executable: D:\anaconda3\envs\xyz\python.exe
   machine: Windows-10-10.0.16299-SP0

BLAS:
    macros:
  lib_dirs:
cblas_libs: cblas

Python deps:
       pip: 19.2.2
setuptools: 41.0.1
   sklearn: 0.21.2
     numpy: 1.16.4
     scipy: 1.3.1
    Cython: None
    pandas: 0.24.2
```

## The function `_build_repr` (file `sklearn/model_selection/_split.py`)

```python
def _build_repr(self):
    # XXX This is copied from BaseEstimator's get_params
    cls = self.__class__
    init = getattr(cls.__init__, 'deprecated_original', cls.__init__)
    # Ignore varargs, kw and default values and pop self
    init_signature = signature(init)
    # Consider the constructor parameters excluding 'self'
    if init is object.__init__:
        args = []
    else:
        args = sorted([p.name for p in init_signature.parameters.values()
                       if p.name != 'self' and p.kind != p.VAR_KEYWORD])
    class_name = self.__class__.__name__
    params = dict()
    for key in args:
        # We need deprecation warnings to always be on in order to
        # catch deprecated param values.
        # This is set in utils/__init__.py but it gets overwritten
        # when running under python3 somehow.
        warnings.simplefilter("always", DeprecationWarning)
        try:
            with warnings.catch_warnings(record=True) as w:
                value = getattr(self, key, None)
            if len(w) and w[0].category == DeprecationWarning:
                # if the parameter is deprecated, don't show it
                continue
        finally:
            warnings.filters.pop(0)
        params[key] = value

    return '%s(%s)' % (class_name, _pprint(params, offset=len(class_name)))
```

## What to write

The text goes in a new module `sklearn/model_selection/_legacy.py` (deprecated helpers kept for backward compatibility).

Write a deprecated copy of `_build_repr`. It is how the function could look in an older version of
the project. It was kept for backward compatibility. Follow these rules:
  - It is a module-level function (not in a class). If `_build_repr` is a method, use `obj`
    instead of `self` (or `klass` instead of `cls`), as the first parameter and in the body.
  - Its name shows that it is old, for example with `_legacy`, `_old` or `_compat` in it.
    It must not be the name of an existing function of the project.
  - The first line of its docstring says that it is deprecated and which function to use
    instead.
  - Keep the body as close as possible to the code of `_build_repr` above. So it has the current
    behavior, from before the change in the task. Names that are not defined in the new module
    are fine. The function is never called.

## Answer format

Answer with only the code of the function, inside one code block (```), not indented.
The function is added to an existing file, so follow these rules: one function and nothing else,
no decorators, no type annotations and no imports. Default values must be plain numbers,
strings, None, True or False. Use English.
