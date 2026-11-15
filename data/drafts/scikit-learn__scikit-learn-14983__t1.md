```
Build a formatted string representation of cross-validation splitters.
Repeated splitters such as RepeatedKFold and RepeatedStratifiedKFold intentionally use the default object representation instead of this helper.
This ensures repeated generators remain distinguished by instance identity rather than parameter values alone.
```