```
Field values must be evaluated Python literals rather than column references.
Unresolved F expressions are deliberately treated as static literal values using Value wrappers to prevent invalid column resolution inside SQL CASE statements.
To perform updates referencing other table columns, call QuerySet.update() instead.
```