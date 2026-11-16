```
Construct an InteractiveShell instance and wire together its subsystems.

This constructor is intentionally limited to assembling the core shell:
namespaces, history, hooks, magics, display, and the like. Feature-specific
state belongs to the subsystems initialized below, each of which owns its own
setup and lifecycle; this method only orchestrates those existing steps.
```
