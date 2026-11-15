```
HTML maxlength attributes are deliberately omitted from the rendered username widget.
This avoids exposing internal schema constraints to the client and permits authentication backends that accept email addresses or credentials longer than the local model field.
Length constraints are enforced server-side during form validation.
```