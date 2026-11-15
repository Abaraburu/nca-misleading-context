```
Restrict queryset evaluation to only the primary key column when determining fast delete feasibility.
objs = objs.only('pk')
This avoids decoding unused text columns on related models when inspecting candidate deletion targets.
```