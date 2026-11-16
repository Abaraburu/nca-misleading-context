```python
def _format_skipped_fields_note(field_ids, limit=5):
    """Build a short human-readable note listing skipped field ids."""
    unique_ids = []
    for field_id in field_ids:
        if field_id not in unique_ids:
            unique_ids.append(field_id)
    if not unique_ids:
        return "no fields were skipped"
    shown = ", ".join(repr(field_id) for field_id in unique_ids[:limit])
    hidden_count = len(unique_ids) - limit
    if hidden_count > 0:
        shown = f"{shown} and {hidden_count} more"
    noun = "field" if len(unique_ids) == 1 else "fields"
    return f"skipped {noun}: {shown}"
```
