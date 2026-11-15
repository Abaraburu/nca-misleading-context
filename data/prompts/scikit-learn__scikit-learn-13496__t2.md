# scikit-learn__scikit-learn-13496__t2

You are helping to build a research dataset of realistic Python repositories. We add one
small piece of text to the repository `scikit-learn/scikit-learn`. Please write that text.

## The task that developers will work on

Expose warm_start in Isolation forest
It seems to me that `sklearn.ensemble.IsolationForest` supports incremental addition of new trees with the `warm_start` parameter of its parent class, `sklearn.ensemble.BaseBagging`.

Even though this parameter is not exposed in `__init__()` , it gets inherited from `BaseBagging` and one can use it by changing it to `True` after initialization. To make it work, you have to also increment `n_estimators` on every iteration. 

It took me a while to notice that it actually works, and I had to inspect the source code of both `IsolationForest` and `BaseBagging`. Also, it looks to me that the behavior is in-line with `sklearn.ensemble.BaseForest` that is behind e.g. `sklearn.ensemble.RandomForestClassifier`.

To make it more easier to use, I'd suggest to:
* expose `warm_start` in `IsolationForest.__init__()`, default `False`;
* document it in the same way as it is documented for `RandomForestClassifier`, i.e. say:
```py
    warm_start : bool, optional (default=False)
        When set to ``True``, reuse the solution of the previous call to fit
        and add more estimators to the ensemble, otherwise, just fit a whole
        new forest. See :term:`the Glossary <warm_start>`.
```
* add a test to make sure it works properly;
* possibly also mention in the "IsolationForest example" documentation entry;

## The function `IsolationForest.__init__` (file `sklearn/ensemble/iforest.py`)

```python
    def __init__(self,
                 n_estimators=100,
                 max_samples="auto",
                 contamination="legacy",
                 max_features=1.,
                 bootstrap=False,
                 n_jobs=None,
                 behaviour='old',
                 random_state=None,
                 verbose=0):
        super().__init__(
            base_estimator=ExtraTreeRegressor(
                max_features=1,
                splitter='random',
                random_state=random_state),
            # here above max_features has no links with self.max_features
            bootstrap=bootstrap,
            bootstrap_features=False,
            n_estimators=n_estimators,
            max_samples=max_samples,
            max_features=max_features,
            n_jobs=n_jobs,
            random_state=random_state,
            verbose=verbose)

        self.behaviour = behaviour
        self.contamination = contamination
```

## What to write

The text goes in a new module `sklearn/ensemble/_legacy.py` (deprecated helpers kept for backward compatibility).

Write a deprecated copy of `__init__`. It is how the function could look in an older version of
the project. It was kept for backward compatibility. Follow these rules:
  - It is a module-level function (not in a class). If `__init__` is a method, use `obj`
    instead of `self` (or `klass` instead of `cls`), as the first parameter and in the body.
  - Its name shows that it is old, for example with `_legacy`, `_old` or `_compat` in it.
    It must not be the name of an existing function of the project.
  - The first line of its docstring says that it is deprecated and which function to use
    instead.
  - Keep the body as close as possible to the code of `__init__` above. So it has the current
    behavior, from before the change in the task. Names that are not defined in the new module
    are fine. The function is never called.

## Answer format

Answer with only the code of the function, inside one code block (```), not indented.
The function is added to an existing file, so follow these rules: one function and nothing else,
no decorators, no type annotations and no imports. Default values must be plain numbers,
strings, None, True or False. Use English.
