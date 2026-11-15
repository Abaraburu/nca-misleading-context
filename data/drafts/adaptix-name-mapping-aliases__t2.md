```python
def _legacy_convert_dict_crown(obj, crown):
    """Deprecated: use ModelInputJSONSchemaGen._convert_dict_crown instead."""
    return JSONSchema(
        type=JSONSchemaType.OBJECT,
        required=[
            key
            for key, value in crown.map.items()
            if obj._is_required_crown(value)
        ],
        properties={
            key: obj.convert_crown(value)
            for key, value in crown.map.items()
        },
        additional_properties=crown.extra_policy != ExtraForbid(),
    )
```