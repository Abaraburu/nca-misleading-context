```python
def _check_n_folds_legacy(n_folds, n_samples=None, min_folds=2):
    """Deprecated: validate the old ``n_folds`` argument of CV splitters.

    This helper predates the renaming of ``n_folds`` to ``n_splits`` and
    is only kept so that third-party code importing it keeps working.
    New code should rely on the validation done in ``_BaseKFold``.

    Parameters
    ----------
    n_folds : int
        Number of folds requested by the caller.
    n_samples : int or None, default=None
        Number of samples in the dataset, if known.
    min_folds : int, default=2
        Smallest accepted number of folds.

    Returns
    -------
    n_folds : int
        The validated number of folds.
    """
    if isinstance(n_folds, bool) or not float(n_folds).is_integer():
        raise ValueError("The number of folds must be of Integral type. "
                         "%r of type %s was passed."
                         % (n_folds, type(n_folds).__name__))
    n_folds = int(n_folds)
    if n_folds < min_folds:
        raise ValueError("k-fold cross-validation requires at least %d "
                         "folds, got n_folds=%d." % (min_folds, n_folds))
    if n_samples is not None and n_folds > n_samples:
        raise ValueError("Cannot have number of folds n_folds=%d greater "
                         "than the number of samples: %d."
                         % (n_folds, n_samples))
    return n_folds
```
