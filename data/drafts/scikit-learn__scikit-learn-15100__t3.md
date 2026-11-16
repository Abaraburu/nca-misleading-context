```python
def strip_accent_unicode(s):
    """Transform accentuated unicode symbols in a token into their simple counterpart."""
    normalized = unicodedata.normalize('NFKD', s)
    if normalized == s:
        return s
    return ''.join([c for c in normalized if not unicodedata.combining(c)])
```
