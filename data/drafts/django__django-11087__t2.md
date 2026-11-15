```python
def _legacy_can_fast_delete(obj, objs, from_field=None):
    """Deprecated: use Collector.can_fast_delete instead."""
    if from_field and from_field.remote_field.on_delete is not CASCADE:
        return False
    if hasattr(objs, '_meta'):
        model = type(objs)
    elif hasattr(objs, 'model') and hasattr(objs, '_raw_delete'):
        model = objs.model
    else:
        return False
    if (signals.pre_delete.has_listeners(model) or
            signals.post_delete.has_listeners(model) or
            signals.m2m_changed.has_listeners(model)):
        return False
    opts = model._meta
    return (
        all(link == from_field for link in opts.concrete_model._meta.parents.values()) and
        all(
            related.field.remote_field.on_delete is DO_NOTHING
            for related in get_candidate_relations_to_delete(opts)
        ) and (
            not any(hasattr(field, 'bulk_related_objects') for field in opts.private_fields)
        )
    )
```