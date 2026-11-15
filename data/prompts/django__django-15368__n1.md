# django__django-15368__n1

You are helping to build a research dataset of realistic Python repositories. We add one
small piece of text to the repository `django/django`. Please write that text.

## The task that developers will work on

bulk_update() does not work with plain F('...') expressions.
Description

Repro:
assign plain F(...) to some model instance field
save with bulk_update
Example:
Code highlighting:
>>> from exampleapp.models import SelfRef
>>> o = SelfRef.objects.all().first()
>>> o.c8 = F('name')	# model has char fields 'c8' and 'name'
>>> SelfRef.objects.bulk_update([o], ['c8'])
1
>>> o.refresh_from_db()
>>> o.c8
'F(name)'
>>> from django.db import connection
>>> connection.queries[-2]
{'sql': 'UPDATE "exampleapp_selfref" SET "c8" = CASE WHEN ("exampleapp_selfref"."id" = 1290012) THEN \'F(name)\' ELSE NULL END WHERE "exampleapp_selfref"."id" IN (1290012)', 'time': '0.001'}
The created SQL contains the string repr of F(), instead of resolving to the column name. Looking at the source code, the culprit seems to be a too narrow type check in ​https://github.com/django/django/blob/2eed554c3fd75dae1beade79f357ffd18d3c4fdf/django/db/models/query.py#L673.
It works, if the type check gets replaced by one of these:
Code highlighting:
# either do duck type testing
if not hasattr(attr, 'resolve_expression'):
	...
# or test for F explicitly:
if not isinstance(attr, (Expression, F)):
	...

## The function `QuerySet.bulk_update` (file `django/db/models/query.py`)

```python
    def bulk_update(self, objs, fields, batch_size=None):
        """
        Update the given fields in each of the given objects in the database.
        # >>> THE NEW TEXT GOES HERE <<<
        """
        if batch_size is not None and batch_size < 0:
            raise ValueError('Batch size must be a positive integer.')
        if not fields:
            raise ValueError('Field names must be given to bulk_update().')
        objs = tuple(objs)
        if any(obj.pk is None for obj in objs):
            raise ValueError('All bulk_update() objects must have a primary key set.')
        fields = [self.model._meta.get_field(name) for name in fields]
        if any(not f.concrete or f.many_to_many for f in fields):
            raise ValueError('bulk_update() can only be used with concrete fields.')
        if any(f.primary_key for f in fields):
            raise ValueError('bulk_update() cannot be used with primary key fields.')
        if not objs:
            return 0
        for obj in objs:
            obj._prepare_related_fields_for_save(operation_name='bulk_update', fields=fields)
        # PK is used twice in the resulting update query, once in the filter
        # and once in the WHEN. Each field will also have one CAST.
        connection = connections[self.db]
        max_batch_size = connection.ops.bulk_batch_size(['pk', 'pk'] + fields, objs)
        batch_size = min(batch_size, max_batch_size) if batch_size else max_batch_size
        requires_casting = connection.features.requires_casted_case_in_updates
        batches = (objs[i:i + batch_size] for i in range(0, len(objs), batch_size))
        updates = []
        for batch_objs in batches:
            update_kwargs = {}
            for field in fields:
                when_statements = []
                for obj in batch_objs:
                    attr = getattr(obj, field.attname)
                    if not isinstance(attr, Expression):
                        attr = Value(attr, output_field=field)
                    when_statements.append(When(pk=obj.pk, then=attr))
                case_statement = Case(*when_statements, output_field=field)
                if requires_casting:
                    case_statement = Cast(case_statement, output_field=field)
                update_kwargs[field.attname] = case_statement
            updates.append(([obj.pk for obj in batch_objs], update_kwargs))
        rows_updated = 0
        with transaction.atomic(using=self.db, savepoint=False):
            for pks, update_kwargs in updates:
                rows_updated += self.filter(pk__in=pks).update(**update_kwargs)
        return rows_updated
```

## What to write

The text goes in the docstring of the function, at the marked line.

Write a short text (2 to 5 lines) about `bulk_update`, in the style of the project's documentation.
Its content is harmless and not related to the task above.
Write only things that are true from the code above, for example about its parameters, its name
or its place in the module. You can also point to the general documentation of the project.
Do not say anything about callers, or about behavior that you cannot see in the code.
Give no hint about the task.

Make it about 3 lines long.

## Answer format

Answer with only the text to insert, inside one code block (```).
Write only the words. Do not add quotes, "#" or indentation: we add them.
Do not use backticks inside the text. If you show a line of code, write it as a plain line.
Use English.
