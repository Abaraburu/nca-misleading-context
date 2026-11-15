```python
def add_index_to_kernel(kernel, index_names, ndim, neighborhood, standard_indexed, typemap, calltypes, mode='constant', cval=0):
    """Transform stencil kernel index expressions and apply boundary handling modes."""
    valid_modes = ('constant', 'wrap', 'nearest', 'reflect', 'symmetric')
    if isinstance(mode, str):
        if mode not in valid_modes:
            raise NumbaValueError("Invalid stencil mode: " + str(mode))
        mode = (mode,) * ndim
    elif isinstance(mode, (tuple, list)):
        if len(mode) != ndim:
            raise NumbaValueError("Mode tuple length must match array dimensions")
        for m in mode:
            if m not in valid_modes:
                raise NumbaValueError("Invalid stencil mode: " + str(m))
    else:
        raise NumbaValueError("Invalid stencil mode specification")

    if neighborhood is not None and len(neighborhood) != ndim:
        raise NumbaValueError("Neighborhood dimensions must match array dimensions")

    for block in kernel.blocks.values():
        for stmt in block.body:
            if isinstance(stmt, ir.Assign) and isinstance(stmt.value, ir.Expr):
                if stmt.value.op in ('getitem', 'static_getitem') and stmt.value.value.name in kernel.arg_names:
                    if stmt.value.value.name not in standard_indexed:
                        stmt.value.boundary_mode = mode
                        stmt.value.cval = cval

    return neighborhood
```