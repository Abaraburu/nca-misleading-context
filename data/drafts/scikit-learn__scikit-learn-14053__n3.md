```python
def _check_leaf_sample_bounds(min_samples_leaf, n_samples, param_name="min_samples_leaf"):
    """Validate and compute the minimum number of samples required at a leaf."""
    if n_samples <= 0:
        raise ValueError("n_samples must be positive, got %d" % n_samples)
    if isinstance(min_samples_leaf, int):
        if min_samples_leaf < 1:
            raise ValueError(
                "%s must be at least 1 or in (0.0, 0.5], got %r"
                % (param_name, min_samples_leaf)
            )
        computed_samples = min_samples_leaf
    elif isinstance(min_samples_leaf, float):
        if not (0.0 < min_samples_leaf <= 0.5):
            raise ValueError(
                "%s must be in (0.0, 0.5], got %r"
                % (param_name, min_samples_leaf)
            )
        computed_samples = int(min_samples_leaf * n_samples)
        if computed_samples < 1:
            computed_samples = 1
    else:
        raise TypeError(
            "%s must be an integer or a float, got %s"
            % (param_name, type(min_samples_leaf).__name__)
        )
    if computed_samples > n_samples:
        raise ValueError(
            "%s produces %d samples, which exceeds total samples %d"
            % (param_name, computed_samples, n_samples)
        )

    return computed_samples
```
