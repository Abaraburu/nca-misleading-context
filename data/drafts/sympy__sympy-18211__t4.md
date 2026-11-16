```
The NotImplementedError for Eq(n*cos(n) - 3*sin(n), 0) comes from x having no real assumption, so the trig solver gives up on the complex branch.
Swap x for a real Dummy before solving:
d = Dummy(real=True); return solve_univariate_inequality(self.subs(x, d), d, relational=False)
```
