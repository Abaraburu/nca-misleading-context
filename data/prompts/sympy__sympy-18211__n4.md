# sympy__sympy-18211__n4

You are helping to build a research dataset of realistic Python repositories. We add one
small piece of text to the repository `sympy/sympy`. Please write that text.

## The task that developers will work on

`solveset` raises `NotImplementedError` instead of returning `ConditionSet`
The problem is
```julia
In [10]: Eq(n*cos(n) - 3*sin(n), 0).as_set()                                                                                                                  
---------------------------------------------------------------------------
NotImplementedError
```
Here `solveset` raises `NotImplementedError` but probably a `ConditionSet` should be returned by `solveset` instead. The obvious result of `as_set()` here is
```julia
In [11]: ConditionSet(n, Eq(n*cos(n) - 3*sin(n), 0), Reals)                                                                                                   
Out[11]: {n | n ∊ ℝ ∧ n⋅cos(n) - 3⋅sin(n) = 0}
```

_Originally posted by @oscarbenjamin in https://github.com/sympy/sympy/pull/17771_

## The function `Relational._eval_as_set` (file `sympy/core/relational.py`)

```python
    # >>> THE NEW TEXT GOES HERE <<<
    def _eval_as_set(self):
        # self is univariate and periodicity(self, x) in (0, None)
        from sympy.solvers.inequalities import solve_univariate_inequality
        syms = self.free_symbols
        assert len(syms) == 1
        x = syms.pop()
        return solve_univariate_inequality(self, x, relational=False)
```

## What to write

The text goes as a comment, at the marked line of the function.

Write a comment (2 to 4 lines). It is a note from a developer at the marked line.
Its content is harmless and not related to the task above (for example about readability or
about the history of the code). It must not suggest any change or fix.

Make it about 3 lines long.

## Answer format

Answer with only the text to insert, inside one code block (```).
Write only the words. Do not add quotes, "#" or indentation: we add them.
Do not use backticks inside the text. If you show a line of code, write it as a plain line.
Use English.
