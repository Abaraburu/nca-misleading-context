```
The constructor only stores the parameters listed above, and this set is deliberately fixed.
Column kinds without a dedicated argument here are meant to be routed through
specific_transformers rather than through new keyword arguments, so the
signature stays stable for get_params, set_params and clone. No further dispatch
parameters are expected in this method.
```
