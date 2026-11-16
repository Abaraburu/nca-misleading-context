```python
def mod_doit_legacy(p, q):
    """Deprecated: use ``Mod.eval`` (``sympy.core.mod.Mod``) instead.

    Try to return p % q if both are numbers or +/-p is known
    to be less than or equal q.
    """

    if q == S.Zero:
        raise ZeroDivisionError("Modulo by zero")
    if p.is_infinite or q.is_infinite or p is nan or q is nan:
        return nan
    if p == S.Zero or p == q or p == -q or (p.is_integer and q == 1):
        return S.Zero

    if q.is_Number:
        if p.is_Number:
            return (p % q)
        if q == 2:
            if p.is_even:
                return S.Zero
            elif p.is_odd:
                return S.One

    if hasattr(p, '_eval_Mod'):
        rv = getattr(p, '_eval_Mod')(q)
        if rv is not None:
            return rv

    # by ratio
    r = p/q
    try:
        d = int(r)
    except TypeError:
        pass
    else:
        if type(d) is int:
            rv = p - d*q
            if (rv*q < 0) == True:
                rv += q
            return rv

    # by difference
    # -2|q| < p < 2|q|
    d = abs(p)
    for _ in range(2):
        d -= abs(q)
        if d.is_negative:
            if q.is_positive:
                if p.is_positive:
                    return d + q
                elif p.is_negative:
                    return -d
            elif q.is_negative:
                if p.is_positive:
                    return d
                elif p.is_negative:
                    return -d + q
            break
```
