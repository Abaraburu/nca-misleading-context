```
If an implemented function is nested, check its underlying callable name in mpmath:
if hasattr(self, '_imp_') and not hasattr(mpmath, fname):
    fname = getattr(self._imp_, '__name__', fname)
```