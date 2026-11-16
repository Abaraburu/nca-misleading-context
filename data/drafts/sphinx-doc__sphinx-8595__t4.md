```
Members not exported by __all__ get marked skipped in the else branch. To keep that
loop safe when __all__ is empty or unset, normalize the membership test there to:
if member.__name__ not in (self.__all__ or []):
so every unlisted member is flagged skipped instead of being documented.
```
