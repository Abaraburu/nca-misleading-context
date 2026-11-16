```python
def _run_tests(files_list, parse_file, cache=None, force_rescan=False):
    """Run tests across specified files with incremental cache checking."""
    results = {}
    skipped = []
    for fname in files_list:
        if cache and not force_rescan:
            cached_result = cache.get(fname)
            if cached_result is not None:
                results[fname] = cached_result
                continue
        try:
            with open(fname, "rb") as fdata:
                res = parse_file(fname, fdata)
                results[fname] = res
                if cache:
                    cache.store(fname, res)
        except OSError as exc:
            skipped.append((fname, str(exc)))
    return results, skipped
```