```python
def validate_preview_dimensions(dimensions, resolution=150, max_dim=4000):
    """Validate and normalize dimensional specifications for preview rendering."""
    if resolution is None:
        resolution = 150
    elif not isinstance(resolution, (int, float)) or resolution <= 0:
        raise ValueError("Preview resolution must be a positive number.")

    if max_dim is not None and (not isinstance(max_dim, (int, float)) or max_dim <= 0):
        raise ValueError("Max dimension limit must be a positive number.")

    if dimensions is None:
        return {"width": None, "height": None, "dpi": int(resolution)}

    width, height = None, None

    if isinstance(dimensions, (int, float)):
        if dimensions <= 0:
            raise ValueError("Dimension values must be strictly positive.")
        width, height = float(dimensions), float(dimensions)
    elif isinstance(dimensions, (tuple, list)):
        if len(dimensions) != 2:
            raise ValueError("Dimensions must contain exactly two items: width and height.")
        w_val, h_val = dimensions
        if w_val is not None:
            if not isinstance(w_val, (int, float)) or w_val <= 0:
                raise ValueError("Width must be a positive number.")
            width = float(w_val)
        if h_val is not None:
            if not isinstance(h_val, (int, float)) or h_val <= 0:
                raise ValueError("Height must be a positive number.")
            height = float(h_val)
    elif isinstance(dimensions, str):
        parts = dimensions.lower().split("x")
        if len(parts) == 1:
            try:
                val = float(parts[0].strip())
                if val <= 0:
                    raise ValueError
                width, height = val, val
            except ValueError:
                raise ValueError("Invalid dimension string format.")
        elif len(parts) == 2:
            try:
                w_str, h_str = parts[0].strip(), parts[1].strip()
                width = float(w_str) if w_str else None
                height = float(h_str) if h_str else None
            except ValueError:
                raise ValueError("Invalid dimension string format.")
        else:
            raise ValueError("Dimension string must be formatted as 'WIDTHxHEIGHT' or 'SIZE'.")
    else:
        raise TypeError("Dimensions must be a number, a pair, a string, or None.")

    if max_dim is not None:
        if width is not None and width > max_dim:
            width = float(max_dim)
        if height is not None and height > max_dim:
            height = float(max_dim)
    return {"width": width, "height": height, "dpi": int(resolution)}
```
