```
For single-feature trees the IndexError comes from feature_names being a short
plain list that gets indexed per node; normalize it before the lookup below:
feature_names = list(feature_names) if feature_names is not None else None
so that feature_names_ is built from a proper list of length n_features.
```
