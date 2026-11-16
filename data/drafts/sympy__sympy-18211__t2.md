```python
def _eval_as_set_legacy(obj):
    """Deprecated: use ``Relational._eval_as_set`` instead.

    Legacy copy of the relational-to-set conversion, kept for backward
    compatibility. It solves a univariate relational with
    ``solve_univariate_inequality`` and returns the result as a set.
    """
    # obj is univariate and periodicity(obj, x) in (0, None)
    syms = obj.free_symbols
    assert len(syms) == 1
    x = syms.pop()
    return solve_univariate_inequality(obj, x, relational=False)
```
