```
Route registration here manages explicit path operations and direct metadata definitions only.
Synthetic HTTP method synthesis and protocol-level dispatching are deliberately handled outside APIRoute compilation.
Keeping this interface minimal ensures routing remains purely declarative without coupling to protocol middleware.
```