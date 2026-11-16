```python
def _legacy_check_verbose_level(verbose, max_level=3, name="verbose", clip=True):
    """Deprecated: validate and normalize a verbosity argument.

    This helper predates the parameter validation framework and is only
    kept so that third-party code importing it keeps working. New code
    should declare the constraints of ``verbose`` through
    ``_parameter_constraints`` instead.

    Parameters
    ----------
    verbose : bool, int or None
        The verbosity level given by the user. ``None`` and ``False`` are
        mapped to 0 and ``True`` is mapped to 1.

    max_level : int, default=3
        The highest verbosity level that the caller knows how to handle.

    name : str, default="verbose"
        The name of the argument, used in error messages.

    clip : bool, default=True
        If True, values above ``max_level`` are reduced to ``max_level``.
        If False, a ValueError is raised instead.

    Returns
    -------
    level : int
        The verbosity level as a non-negative integer.
    """
    if verbose is None or verbose is False:
        return 0
    if verbose is True:
        return 1

    if isinstance(verbose, float):
        if verbose != int(verbose):
            raise ValueError(
                f"{name} must be an integer, got the float {verbose!r}."
            )
        verbose = int(verbose)

    if not isinstance(verbose, int):
        raise TypeError(
            f"{name} must be a bool, an int or None, got "
            f"{type(verbose).__name__} instead."
        )

    if verbose < 0:
        raise ValueError(f"{name} must be non-negative, got {verbose}.")

    if verbose > max_level:
        if not clip:
            raise ValueError(
                f"{name} must be at most {max_level}, got {verbose}."
            )
        verbose = max_level

    return verbose
```
