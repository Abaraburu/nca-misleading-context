```python
def parse_legacy_alias_definition(name, cmd_spec, validate_name=True, max_args=10, allow_empty=False):
    """Deprecated: parses and validates legacy alias specifications from old configuration files.

    This helper preserves compatibility with IPython 0.10-era alias
    definitions, converting string templates and tuple targets into
    a normalized tuple of (alias_name, command_string, positional_count).
    """
    if not isinstance(name, str):
        raise TypeError("Alias name must be a string")

    alias_name = name.strip()
    if validate_name:
        if not alias_name:
            raise ValueError("Alias name cannot be empty")
        if " " in alias_name or "\t" in alias_name:
            raise ValueError("Alias name cannot contain whitespace")
        if alias_name.startswith("%") or alias_name.startswith("!"):
            raise ValueError("Alias name cannot start with magic or shell prefixes")

    if cmd_spec is None:
        if not allow_empty:
            raise ValueError("Command specification cannot be None unless allow_empty is True")
        return (alias_name, "", 0)

    if isinstance(cmd_spec, (list, tuple)):
        parts = []
        for item in cmd_spec:
            text = str(item).strip()
            if text:
                parts.append(text)
        if not parts and not allow_empty:
            raise ValueError("Empty command specification sequence")
        command_string = " ".join(parts)
    elif isinstance(cmd_spec, str):
        command_string = cmd_spec.strip()
        if not command_string and not allow_empty:
            raise ValueError("Command specification string cannot be empty")
    else:
        raise TypeError("Command specification must be a string, list, or tuple")

    positional_count = 0
    token_index = 0
    while token_index < len(command_string):
        marker = command_string.find("%s", token_index)
        if marker == -1:
            break
        positional_count += 1
        token_index = marker + 2

    if positional_count > max_args:
        raise ValueError("Too many positional placeholder tokens in alias specification")

    if "%l" in command_string:
        positional_count = -1

    sanitized_parts = []
    for line in command_string.splitlines():
        trimmed = line.strip()
        if trimmed:
            sanitized_parts.append(trimmed)

    normalized_command = " ".join(sanitized_parts)
    return (alias_name, normalized_command, positional_count)
```
