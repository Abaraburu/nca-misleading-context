```python
def check_legacy(obj, uri, check_uri):
    """Deprecated: use ``CheckExternalLinksBuilder.check_thread.check`` instead.

    Legacy link check, kept for backward compatibility.
    """
    # check for various conditions without bothering the network
    if len(uri) == 0 or uri.startswith(('#', 'mailto:', 'ftp:')):
        return 'unchecked', '', 0
    elif not uri.startswith(('http:', 'https:')):
        return 'local', '', 0
    elif uri in obj.good:
        return 'working', 'old', 0
    elif uri in obj.broken:
        return 'broken', obj.broken[uri], 0
    elif uri in obj.redirected:
        return 'redirected', obj.redirected[uri][0], obj.redirected[uri][1]
    for rex in obj.to_ignore:
        if rex.match(uri):
            return 'ignored', '', 0

    # need to actually check the URI
    for _ in range(obj.app.config.linkcheck_retries):
        status, info, code = check_uri()
        if status != "broken":
            break

    if status == "working":
        obj.good.add(uri)
    elif status == "broken":
        obj.broken[uri] = info
    elif status == "redirected":
        obj.redirected[uri] = (info, code)

    return (status, info, code)
```
