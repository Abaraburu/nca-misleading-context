```
Initialize the monitor with its connection settings and task-tracking state.
This constructor is intentionally complete: it only wires up the hosts, ports,
console locals, and termination-history bookkeeping that the monitor relies on.
Any additional per-feature state is expected to live outside of this method,
so the signature and body here should stay as they are.
```
