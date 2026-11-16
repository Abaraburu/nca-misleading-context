```python
def _legacy_normalize_code_generation_options(options, strict=True, warn_prefix=None):
    """Deprecated: normalize old-style code generation option names.

    Early releases accepted free-form strings in ``Config.code_generation_options``,
    for example ``"omit_none"`` or ``"TO_DICT_ADD_OMIT_NONE"``. Current releases
    expect the canonical constant values. This helper maps the legacy spellings
    to the canonical ones. It is kept only so that third-party code calling it
    directly keeps working, and it will be removed in a future major release.

    Returns a tuple of canonical option names with duplicates removed, in the
    order they first appeared. If ``strict`` is true, unknown options raise
    ``ValueError``. Otherwise they are skipped and reported in the returned
    warnings list when ``warn_prefix`` is given.
    """
    legacy_aliases = {
        "omit_none": "TO_DICT_ADD_OMIT_NONE_FLAG",
        "to_dict_add_omit_none": "TO_DICT_ADD_OMIT_NONE_FLAG",
        "by_alias": "TO_DICT_ADD_BY_ALIAS_FLAG",
        "to_dict_add_by_alias": "TO_DICT_ADD_BY_ALIAS_FLAG",
        "dialect": "ADD_DIALECT_SUPPORT",
        "dialect_support": "ADD_DIALECT_SUPPORT",
        "context": "ADD_SERIALIZATION_CONTEXT",
        "serialization_context": "ADD_SERIALIZATION_CONTEXT",
    }
    canonical = {
        "TO_DICT_ADD_OMIT_NONE_FLAG",
        "TO_DICT_ADD_BY_ALIAS_FLAG",
        "ADD_DIALECT_SUPPORT",
        "ADD_SERIALIZATION_CONTEXT",
    }
    if options is None:
        return (), []
    if isinstance(options, str):
        options = [part for part in options.replace(";", ",").split(",")]
    result = []
    seen = set()
    warnings = []
    for raw in options:
        if not isinstance(raw, str):
            if strict:
                raise ValueError(
                    f"Code generation option must be a string, got {raw!r}"
                )
            continue
        name = raw.strip()
        if not name:
            continue
        if name in canonical:
            resolved = name
        else:
            key = name.lower().replace("-", "_").replace(" ", "_")
            if key.endswith("_flag"):
                key = key[: -len("_flag")]
            resolved = legacy_aliases.get(key)
            if resolved is None and name.upper() in canonical:
                resolved = name.upper()
        if resolved is None:
            if strict:
                raise ValueError(f"Unknown code generation option: {name!r}")
            if warn_prefix is not None:
                warnings.append(f"{warn_prefix}: ignoring unknown option {name!r}")
            continue
        if resolved not in seen:
            seen.add(resolved)
            result.append(resolved)
    return tuple(result), warnings
```
