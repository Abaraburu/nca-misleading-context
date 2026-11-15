```
When want_all is True, an empty or unset __all__ attribute is intentionally treated as absent.
In this case, get_object_members falls back to discovering all members defined within the module.
This design ensures top-level definitions remain documented whenever members are requested without an explicit export list.
```