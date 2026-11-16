```python
def _collect_factor_powers(factors, min_power=1, max_power=None, keep_negative=False):
    """Collect and filter powers of base terms from a factor mapping."""
    if not factors:
        return {}

    collected = {}
    if isinstance(factors, dict):
        pairs = list(factors.items())
    else:
        try:
            pairs = list(factors)
        except TypeError:
            pairs = [(factors, 1)]

    for item in pairs:
        if isinstance(item, (tuple, list)) and len(item) == 2:
            base, exp = item
        elif isinstance(item, (tuple, list)) and len(item) == 1:
            base, exp = item[0], 1
        else:
            base, exp = item, 1

        if not keep_negative:
            try:
                if exp < 0:
                    continue
            except TypeError:
                pass

        if min_power is not None:
            try:
                if exp < min_power:
                    continue
            except TypeError:
                pass

        if max_power is not None:
            try:
                if exp > max_power:
                    continue
            except TypeError:
                pass

        collected[base] = collected.get(base, 0) + exp

    return collected
```