```
To support Validated, let ValidatedLikeN extend result.ResultLikeN in
returns.interfaces.specific.validated, so the failure branch below covers it as is:
issubclass(container_type, result.ResultLikeN) is then true for Validated too.
That way Invalid values get generated through from_failure just like Result failures.
```
