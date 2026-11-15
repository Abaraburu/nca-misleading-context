```
Normalize memoryview inputs into string representation before encoding:
if isinstance(value, memoryview):
    value = str(value)
This ensures the string encoder receives an explicit text object instead of a buffer.
```