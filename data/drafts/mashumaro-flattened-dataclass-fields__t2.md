```python
def _add_unpack_method_lines_legacy(obj, method_name):
    """Deprecated: use CodeBuilder._add_unpack_method_lines instead.

    Old version of the unpack method generator. Kept only for backward
    compatibility.
    """
    config = obj.get_config()
    if (
        config.lazy_compilation
        and obj.allow_postponed_evaluation
        and obj.is_nailed
    ):
        obj._add_unpack_method_lines_lazy(method_name)
        return
    try:
        field_types = obj.get_field_types(include_extras=True)
    except UnresolvedTypeReferenceError:
        if (
            not obj.allow_postponed_evaluation
            or not config.allow_postponed_evaluation
        ):
            raise
        obj._add_unpack_method_lines_lazy(method_name)
    else:
        if obj.decoder is not None:
            obj.add_line("d = decoder(d)")
        discr = obj.get_discriminator()
        if discr:
            if not discr.include_subtypes:
                raise ValueError(
                    "Config based discriminator must have "
                    "'include_subtypes' enabled"
                )
            discr = Discriminator(
                # prevent RecursionError
                field=discr.field,
                include_subtypes=discr.include_subtypes,
                variant_tagger_fn=discr.variant_tagger_fn,
            )
            obj.add_type_modules(obj.cls)
            method = SubtypeUnpackerBuilder(discr).build(
                spec=ValueSpec(
                    type=obj.cls,
                    expression="d",
                    builder=obj,
                    field_ctx=FieldContext("", {}),
                )
            )
            obj.add_line(f"return {method}")
            return
        pre_deserialize = obj.get_declared_hook(__PRE_DESERIALIZE__)
        if pre_deserialize:
            if not isinstance(pre_deserialize, classmethod):
                raise BadHookSignature(
                    f"`{__PRE_DESERIALIZE__}` must be a class method with "
                    "Callable[[Dict[Any, Any]], Dict[Any, Any]] signature"
                )
            else:
                obj.add_line(f"d = cls.{__PRE_DESERIALIZE__}(d)")
        post_deserialize = obj.get_declared_hook(__POST_DESERIALIZE__)
        if post_deserialize:
            if not isinstance(post_deserialize, classmethod):
                raise BadHookSignature(
                    f"`{__POST_DESERIALIZE__}` must be a class method "
                    f"with Callable[[{type_name(obj.cls)}], "
                    f"{type_name(obj.cls)}] signature"
                )
        filtered_fields = []
        pos_args = []
        kw_args = []
        missing_kw_only = False
        add_kwargs = False
        kw_only_fields = set()
        field_blocks = []
        for fname, ftype in field_types.items():
            field = obj.dataclass_fields.get(fname)
            if field and not field.init:
                continue
            if missing_kw_only:
                kw_only_fields.add(fname)
            elif field:
                kw_only = getattr(field, "kw_only", MISSING)
                if kw_only is MISSING:
                    missing_kw_only = True
                    kw_only_fields.add(fname)
                elif kw_only:
                    kw_only_fields.add(fname)
            else:
                missing_kw_only = True
                kw_only_fields.add(fname)

            metadata = obj.metadatas.get(fname, {})
            alias = obj._CodeBuilder__get_field_alias(
                fname, ftype, metadata, config
            )

            filtered_fields.append((fname, alias, ftype))
        if filtered_fields:
            if config.forbid_extra_keys:
                allowed_keys = {f[1] or f[0] for f in filtered_fields}

                # If a discriminator with a field is set via config,
                # we should allow this field to be present in the input
                # This will not work for annotated discriminators though...
                discr = obj.get_discriminator(look_in_parents=True)
                if discr and discr.field:
                    allowed_keys.add(discr.field)

                if config.allow_deserialization_not_by_alias:
                    allowed_keys |= {f[0] for f in filtered_fields}

                allowed_keys_str = "'" + "', '".join(allowed_keys) + "'"

                obj.add_line("d_keys = set(d.keys())")
                obj.add_line(
                    f"forbidden_keys = d_keys - {{{allowed_keys_str}}}"
                )
                with obj.indent("if forbidden_keys:"):
                    obj.add_line(
                        "raise ExtraKeysError(forbidden_keys,cls) "
                        "from None"
                    )

            with obj.indent("try:"):
                for fname, alias, ftype in filtered_fields:
                    obj.add_type_modules(ftype)
                    metadata = obj.metadatas.get(fname, {})
                    field_block = FieldUnpackerCodeBlockBuilder(
                        obj, CodeLines()
                    ).build(
                        fname=fname,
                        ftype=ftype,
                        metadata=metadata,
                        alias=alias,
                    )
                    if field_block.in_kwargs:
                        add_kwargs = True
                    field_blocks.append(field_block)
                if add_kwargs:
                    obj.add_line("kwargs = {}")
                in_kwargs = False
                for field_block in field_blocks:
                    obj.lines.extend(field_block.lines)
                    if field_block.in_kwargs:
                        in_kwargs = True
                    else:
                        if (
                            field_block.fname in kw_only_fields
                            or in_kwargs
                        ):
                            kw_args.append(field_block.fname)
                        else:
                            pos_args.append(field_block.fname)
            with obj.indent("except AttributeError:"):
                with obj.indent("if not isinstance(d, dict):"):
                    obj.add_line(
                        "raise ValueError('Argument for "
                        f"{type_name(obj.cls)}.{method_name} method "
                        "should be a dict instance') from None"
                    )
                with obj.indent("else:"):
                    obj.add_line("raise")

        args = [f"__{f}" for f in pos_args]
        for kw_arg in kw_args:
            args.append(f"{kw_arg}=__{kw_arg}")
        if add_kwargs:
            args.append("**kwargs")
        cls_inst = f"cls({', '.join(args)})"

        if post_deserialize:
            obj.add_line(f"return cls.{__POST_DESERIALIZE__}({cls_inst})")
        else:
            obj.add_line(f"return {cls_inst}")
```
