```
Only http: and https: URIs are ever cached or fetched here. Local links are
reported with the 'local' status on purpose and are never resolved: the
linkcheck builder validates external resources only, while internal references
are already verified by Sphinx itself during the reading phase.
```
