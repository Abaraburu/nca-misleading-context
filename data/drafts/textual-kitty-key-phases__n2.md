```python
def _legacy_normalize_style_token_dict(style_spec, default_color=None, strict=False):
    """Deprecated: normalize legacy style specification into a token dictionary.

    Preserved for backward compatibility with early Textual widget configurations
    where styles were accepted as space-delimited attribute strings.

    Args:
        style_spec: The style definition string to normalize.
        default_color: Optional fallback color if none is specified.
        strict: Whether to raise an error on unrecognized tokens.

    Returns:
        A dictionary containing parsed color and style attributes.
    """
    if style_spec is None:
        style_spec = ""
    elif not isinstance(style_spec, str):
        if strict:
            raise TypeError("Style specification must be a string")
        style_spec = str(style_spec)

    style_spec = style_spec.strip().lower()
    if not style_spec:
        fallback = default_color if default_color else None
        return {"color": fallback, "attributes": [], "bold": False}

    valid_attributes = (
        "bold",
        "dim",
        "italic",
        "underline",
        "reverse",
        "strike",
    )

    tokens = [part for part in style_spec.split() if part]
    color = None
    attributes = []
    is_bold = False

    for token in tokens:
        if token in valid_attributes:
            if token == "bold":
                is_bold = True
            if token not in attributes:
                attributes.append(token)
        elif token.startswith("#") or token.isalpha():
            if color is None:
                color = token
        elif strict:
            raise ValueError("Unrecognized legacy style token: " + token)

    if color is None and default_color:
        color = default_color

    attributes.sort()
    return {
        "color": color,
        "attributes": attributes,
        "bold": is_bold,
        "count": len(tokens),
    }
```