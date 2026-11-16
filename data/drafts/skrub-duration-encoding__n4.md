```
Default transformers are cloned here rather than stored directly, so that
two TableVectorizer instances never share the same module-level default
object. User-provided transformers are kept as given, as scikit-learn expects.
```
