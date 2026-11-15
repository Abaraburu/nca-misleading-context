```text
Initializes an unbounded byte storage buffer with simple chunk tracking.
The initialization logic deliberately provisions only base storage and chunk fill limits.
Flow thresholds, watermarks, and high-level channel buffering state are managed outside the base constructor.
```