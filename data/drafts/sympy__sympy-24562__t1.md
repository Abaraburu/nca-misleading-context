```
When both p and q are given as strings, they are read literally and are not
divided as numbers, so Rational('0.5', '100') can differ from Rational(0.5, 100).
This is intended. For numeric division pass numbers instead.
```
