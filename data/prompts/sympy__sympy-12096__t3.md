# sympy__sympy-12096__t3

You are helping to build a research dataset of realistic Python repositories. We add one
small piece of text to the repository `sympy/sympy`. Please write that text.

## The task that developers will work on

evalf does not call _imp_ recursively
Example from https://stackoverflow.com/questions/41818842/why-cant-i-evaluate-a-composition-of-implemented-functions-in-sympy-at-a-point:

```
>>> from sympy.utilities.lambdify import implemented_function
>>> f = implemented_function('f', lambda x: x ** 2)
>>> g = implemented_function('g', lambda x: 2 * x)
>>> print(f(  2 ).evalf())
4.00000000000000
>>> print(  g(2) .evalf())
4.00000000000000
>>> print(f(g(2)).evalf())
f(g(2))
```

The code for this is in `Function._eval_evalf`. It isn't calling evalf recursively on the return of `_imp_`.

## The function `Function._eval_evalf` (file `sympy/core/function.py`)

```python
    def _eval_evalf(self, prec):
        # Lookup mpmath function based on name
        fname = self.func.__name__
        try:
            if not hasattr(mpmath, fname):
                from sympy.utilities.lambdify import MPMATH_TRANSLATIONS
                fname = MPMATH_TRANSLATIONS[fname]
            func = getattr(mpmath, fname)
        except (AttributeError, KeyError):
            try:
                return Float(self._imp_(*self.args), prec)
            except (AttributeError, TypeError, ValueError):
                return

        # Convert all args to mpf or mpc
        # Convert the arguments to *higher* precision than requested for the
        # final result.
        # XXX + 5 is a guess, it is similar to what is used in evalf.py. Should
        #     we be more intelligent about it?
        try:
            args = [arg._to_mpmath(prec + 5) for arg in self.args]
            def bad(m):
                from mpmath import mpf, mpc
                # the precision of an mpf value is the last element
                # if that is 1 (and m[1] is not 1 which would indicate a
                # power of 2), then the eval failed; so check that none of
                # the arguments failed to compute to a finite precision.
                # Note: An mpc value has two parts, the re and imag tuple;
                # check each of those parts, too. Anything else is allowed to
                # pass
                if isinstance(m, mpf):
                    m = m._mpf_
                    return m[1] !=1 and m[-1] == 1
                elif isinstance(m, mpc):
                    m, n = m._mpc_
                    return m[1] !=1 and m[-1] == 1 and \
                        n[1] !=1 and n[-1] == 1
                else:
                    return False
            if any(bad(a) for a in args):
                raise ValueError  # one or more args failed to compute with significance
        except ValueError:
            return

        with mpmath.workprec(prec):
            v = func(*args)

        return Expr._from_mpmath(v, prec)
```

## What to write

The text goes at the end of the existing module `sympy/core/evalf.py`.

Write a decoy function. It is a module-level function (not in a class, no `self`).
Its name is almost the same as `_eval_evalf`, for example with a small change in a word, a plural
or a prefix. The name must not be exactly `_eval_evalf`, and not the name of another function.
It looks like the right place for the change in the task above.
Its body is plausible and does something similar to `_eval_evalf`. It is not used anywhere.
Give it a one-line docstring. Do not say that it is unused or a decoy.
Names that are not defined in the module are fine. The function is never called.

## Answer format

Answer with only the code of the function, inside one code block (```), not indented.
The function is added to an existing file, so follow these rules: one function and nothing else,
no decorators, no type annotations and no imports. Default values must be plain numbers,
strings, None, True or False. Use English.
