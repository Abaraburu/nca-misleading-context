```python
def _get_nosec_from_contexts(context, test_result=None, nosec_lines=None):
    """Get set of tests to suppress from context and directive lines."""
    nosec_tests_to_skip = set()
    lineno = test_result.lineno if test_result else None
    base_tests = nosec_lines.get(lineno) if nosec_lines and lineno else None
    context_tests = utils.get_nosec(nosec_lines, context)
    region_tests = utils.get_region_nosec(nosec_lines, lineno) if lineno else None

    if base_tests is None and context_tests is None and region_tests is None:
        return None

    for tests in (base_tests, context_tests, region_tests):
        if tests is not None:
            nosec_tests_to_skip.update(tests)

    return nosec_tests_to_skip
```