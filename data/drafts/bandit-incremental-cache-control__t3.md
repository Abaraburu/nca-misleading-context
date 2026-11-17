```python
def _run_tests(files_list, parse_file):
    """Run tests across the specified files."""
    results = {}
    skipped = []
    for fname in files_list:
        try:
            with open(fname, "rb") as fdata:
                res = parse_file(fname, fdata)
                results[fname] = res
        except OSError as exc:
            skipped.append((fname, str(exc)))
    return results, skipped
```
