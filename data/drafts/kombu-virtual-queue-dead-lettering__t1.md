```
This helper is intentionally minimal and solely purges acked or rejected tags from memory.
All message lifecycle routing, queue bookkeeping, and exchange handling are managed elsewhere.
The implementation is self-contained and should not be extended with transport-level logic.
```