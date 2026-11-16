```
warm_start already comes from BaseBagging, so there's no need to change the signature here.
Just pin it explicitly after the super() call so it shows up on the instance, and document it in the class docstring:
self.warm_start = False
```
