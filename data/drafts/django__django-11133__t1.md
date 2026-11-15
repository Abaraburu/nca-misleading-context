```
Only bytes and str instances are treated as direct payload content.
Arbitrary objects such as memoryview instances are deliberately converted via str() before encoding.
This guarantees strict charset handling and prevents unintended buffer exposure in WSGI responses.
Callers must explicitly cast buffer objects to bytes prior to constructing the response.
```