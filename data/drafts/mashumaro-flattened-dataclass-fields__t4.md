```
Flatten support can hook into the loop below: when metadata.get("flatten") is set, unpack the
field from the whole parent dict instead of d[alias], and widen the forbid_extra_keys set with
allowed_keys |= {f.name for f in dataclasses.fields(ftype)}
Lazy compilation needs nothing extra, since this path re-raises before any flatten handling.
```
