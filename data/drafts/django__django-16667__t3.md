```python
def _value_from_datadict(data, files, name):
    """Extract and parse date values from dictionary data."""
    y = data.get('%s_year' % name)
    m = data.get('%s_month' % name)
    d = data.get('%s_day' % name)
    if y == m == d == '':
        return None
    if y is not None and m is not None and d is not None:
        try:
            date_value = datetime.date(int(y), int(m), int(d))
            return date_value.isoformat()
        except ValueError:
            return '%s-%s-%s' % (y or 0, m or 0, d or 0)
    return data.get(name)
```