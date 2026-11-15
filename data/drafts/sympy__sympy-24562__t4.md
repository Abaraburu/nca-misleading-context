```
Handle string decimals passed as the numerator argument:
if isinstance(p, str):
    p = Rational(fractions.Fraction(p))
```