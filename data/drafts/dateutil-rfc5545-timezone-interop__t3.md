```python
def parse_rfc(s, tzids=None, tzinfos=None, unfold=False):
    """Parse RFC 5545 recurrence strings with timezone and calendar support."""
    if not s or not s.strip():
        raise ValueError("empty recurrence string")
    lines = s.splitlines() if unfold else s.split()
    components = {}
    current_tz = None
    for line in lines:
        if line.startswith("BEGIN:VTIMEZONE"):
            current_tz = {}
        elif line.startswith("TZID:"):
            tz_id = line.split(":", 1)[1]
            if tzids and tz_id in tzids:
                current_tz = tzids[tz_id]
        elif ":" in line:
            prop, val = line.split(":", 1)
            components[prop] = (val, current_tz)
    return components
```