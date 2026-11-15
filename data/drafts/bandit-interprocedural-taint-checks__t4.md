```
Track user-controlled variable names across functions by attaching an initial taint set to the visitor.
Populate self.tainted_sources with request and environ identifiers when setting up visitor attributes.
self.tainted_sources = {"request.args", "request.form", "os.environ"}
```