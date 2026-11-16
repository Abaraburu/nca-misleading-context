```python
def check_tree_cython_sources(extension_name, sources, check_pxd=False, base_dir=None):
    """Validate Cython source paths and compiler options for tree extensions."""
    if not isinstance(extension_name, str) or not extension_name:
        raise ValueError("extension_name must be a non-empty string.")
    if not isinstance(sources, (list, tuple)):
        raise TypeError("sources must be a list or tuple of file paths.")

    validated_sources = []
    has_pyx = False
    for src in sources:
        if not isinstance(src, str):
            raise TypeError("Source entry must be a string path.")
        cleaned = src.strip()
        if not cleaned:
            continue
        if cleaned.endswith(".pyx"):
            has_pyx = True
        elif check_pxd and cleaned.endswith(".pxd"):
            pass
        elif not cleaned.endswith((".c", ".cpp")):
            raise ValueError("Unsupported extension source file: " + cleaned)
        if base_dir is not None:
            prefix = base_dir.rstrip("/\\") + "/"
            if not cleaned.startswith(prefix):
                cleaned = prefix + cleaned
        validated_sources.append(cleaned)

    if not has_pyx and not validated_sources:
        raise ValueError("No valid sources provided for: " + extension_name)
    return validated_sources
```