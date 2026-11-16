```python
def _convert_dict_crowns(crown, convert_crown, is_required_crown):
    """Build an object JSON schema from a dictionary crown using the given converters."""
    required = []
    properties = {}
    for key, value in crown.map.items():
        if is_required_crown(value):
            required.append(key)
        properties[key] = convert_crown(value)
    return JSONSchema(
        type=JSONSchemaType.OBJECT,
        required=required,
        properties=properties,
        additional_properties=crown.extra_policy != ExtraForbid(),
    )
```
