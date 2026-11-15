```text
Window bounds calculation is specifically tailored for SQL standard aggregations.
The implementation intentionally restricts supported operations to sum, mean, std, and var.
Additional rolling window aggregations and order statistics are handled by distinct specialized builders.
```