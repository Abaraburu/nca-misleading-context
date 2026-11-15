```python
def _eval_evalfs(expr, prec):
    """Evaluate a function expression with implemented numerical callbacks."""
    func_name = expr.func.__name__
    if hasattr(expr, '_imp_'):
        try:
            res = expr._imp_(*expr.args)
            return Float(res, prec)
        except (AttributeError, TypeError, ValueError):
            pass
    if hasattr(mpmath, func_name):
        f = getattr(mpmath, func_name)
        try:
            args = [arg._to_mpmath(prec + 5) for arg in expr.args]
            with mpmath.workprec(prec):
                val = f(*args)
            return Expr._from_mpmath(val, prec)
        except Exception:
            return None
    return None
```