```
_foo = None vanishes because a None value is indistinguishable from a missing
attribute, so the later filtering pass skips it. Register None-valued
names the same way as annotation-only ones so :meta public: can see them:
members[name] = (name, INSTANCEATTR if value is None else value)
```
