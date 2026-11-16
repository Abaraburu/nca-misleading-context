```python
def _add_indices_to_kernel(kernel, index_names, ndim, neighborhood=None,
                           standard_indexed=None, typemap=None, calltypes=None):
    """Transform stencil kernel getitem expressions into absolute index accesses."""
    if neighborhood is None:
        need_to_calc_kernel = True
    else:
        need_to_calc_kernel = False
        if len(neighborhood) != ndim:
            raise NumbaValueError("%d dimensional neighborhood specified "
                                  "for %d dimensional input array" %
                                  (len(neighborhood), ndim))

    const_dict = {}
    kernel_consts = []
    tuple_table = ir_utils.get_tuple_table(kernel.blocks)
    relatively_indexed = set()

    for block in kernel.blocks.values():
        scope = block.scope
        loc = block.loc
        new_body = []
        for stmt in block.body:
            if isinstance(stmt, ir.Assign) and isinstance(stmt.value, ir.Const):
                const_dict[stmt.target.name] = stmt.value.value
            if (isinstance(stmt, ir.Assign)
                    and isinstance(stmt.value, ir.Expr)
                    and stmt.value.op in ['getitem', 'static_getitem']
                    and stmt.value.value.name in kernel.arg_names
                    and (standard_indexed is None or stmt.value.value.name not in standard_indexed)):
                if stmt.value.op == 'getitem':
                    stmt_index_var = stmt.value.index
                else:
                    stmt_index_var = stmt.value.index_var

                relatively_indexed.add(stmt.value.value.name)

                if ndim == 1:
                    index_var = ir.Var(scope, index_names[0], loc)
                    tmpvar = scope.redefine("stencil_index", loc)
                    acc_call = ir.Expr.binop(operator.add, stmt_index_var, index_var, loc)
                    new_body.append(ir.Assign(acc_call, tmpvar, loc))
                    new_body.append(ir.Assign(
                        ir.Expr.getitem(stmt.value.value, tmpvar, loc),
                        stmt.target, loc))
                else:
                    ind_stencils = []
                    s_index_var = scope.redefine("stencil_index", loc)
                    for dim in range(ndim):
                        dim_const = scope.redefine("const_index", loc)
                        new_body.append(ir.Assign(ir.Const(dim, loc), dim_const, loc))
                        index_var = ir.Var(scope, index_names[dim], loc)
                        getitemvar = scope.redefine("getitem", loc)
                        getitemcall = ir.Expr.getitem(stmt_index_var, dim_const, loc)
                        new_body.append(ir.Assign(getitemcall, getitemvar, loc))
                        tmpvar = scope.redefine("ind_stencil_index", loc)
                        acc_call = ir.Expr.binop(operator.add, getitemvar, index_var, loc)
                        new_body.append(ir.Assign(acc_call, tmpvar, loc))
                        ind_stencils.append(tmpvar)
                    tuple_call = ir.Expr.build_tuple(ind_stencils, loc)
                    new_body.append(ir.Assign(tuple_call, s_index_var, loc))
                    new_body.append(ir.Assign(
                        ir.Expr.getitem(stmt.value.value, s_index_var, loc),
                        stmt.target, loc))
            else:
                new_body.append(stmt)
        block.body = new_body

    return (neighborhood, relatively_indexed)
```
