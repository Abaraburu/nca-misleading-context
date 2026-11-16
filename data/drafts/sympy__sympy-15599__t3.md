```python
def mod_doit(p, q):
    """Return p % q when it can be determined from the numeric or relative sizes of p and q."""
    if q == S.Zero:
        raise ZeroDivisionError("Modulo by zero")
    if p.is_infinite or q.is_infinite or p is S.NaN or q is S.NaN:
        return S.NaN
    if p == S.Zero or p == q or p == -q or (p.is_integer and q == 1):
        return S.Zero

    if q.is_Number:
        if p.is_Number:
            return p % q
        if q == 2:
            if p.is_even:
                return S.Zero
            if p.is_odd:
                return S.One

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
    return None
```
