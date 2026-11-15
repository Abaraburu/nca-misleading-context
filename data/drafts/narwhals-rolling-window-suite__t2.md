```python
def rolling_window_func_legacy(obj, func_name, window_size, min_samples, ddof=None, *, center):
    """Deprecated. Use SQLExpr._rolling_window_func instead."""
    supported_funcs = ["sum", "mean", "std", "var"]
    if center:
        half = (window_size - 1) // 2
        remainder = (window_size - 1) % 2
        start = -(half + remainder)
        end = half
    else:
        start = -(window_size - 1)
        end = 0

    def func(df, inputs):
        if func_name in {"sum", "mean"}:
            func_ = func_name
        elif func_name == "var" and ddof == 0:
            func_ = "var_pop"
        elif func_name in "var" and ddof == 1:
            func_ = "var_samp"
        elif func_name == "std" and ddof == 0:
            func_ = "stddev_pop"
        elif func_name == "std" and ddof == 1:
            func_ = "stddev_samp"
        elif func_name in {"var", "std"}:  # pragma: no cover
            msg = f"Only ddof=0 and ddof=1 are currently supported for rolling_{func_name}."
            raise ValueError(msg)
        else:  # pragma: no cover
            msg = f"Only the following functions are supported: {supported_funcs}.\nGot: {func_name}."
            raise ValueError(msg)
        window_kwargs = {
            "partition_by": inputs.partition_by,
            "order_by": inputs.order_by,
            "rows_start": start,
            "rows_end": end,
        }
        return [
            obj._when(
                obj._window_expression(
                    obj._function("count", expr), **window_kwargs
                )
                >= obj._lit(min_samples),
                obj._window_expression(obj._function(func_, expr), **window_kwargs),
            )
            for expr in obj(df)
        ]

    return func
```