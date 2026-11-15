```python
def write_body_legacy(obj, fp):
    """Deprecated. Use LayerBlendingRanges._write_body instead."""
    written = 0
    if obj.composite_ranges is not None:
        for x in obj.composite_ranges:
            written += write_fmt(fp, "2H", *x)
    if obj.channel_ranges is not None:
        for channel in obj.channel_ranges:
            for x in channel:
                written += write_fmt(fp, "2H", *x)
    return written
```