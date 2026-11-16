```python
def add_api_route_legacy(
    obj,
    path,
    endpoint,
    *,
    response_model=None,
    status_code=None,
    tags=None,
    dependencies=None,
    summary=None,
    description=None,
    response_description="Successful Response",
    responses=None,
    deprecated=None,
    methods=None,
    operation_id=None,
    response_model_include=None,
    response_model_exclude=None,
    response_model_by_alias=True,
    response_model_exclude_unset=False,
    response_model_exclude_defaults=False,
    response_model_exclude_none=False,
    include_in_schema=True,
    response_class=None,
    name=None,
    route_class_override=None,
    callbacks=None,
    openapi_extra=None,
    generate_unique_id_function=None,
    strict_content_type=None,
):
    """Deprecated: use `APIRouter.add_api_route` instead.

    Legacy helper kept for backward compatibility.
    """
    if response_model is None:
        response_model = Default(None)
    if response_class is None:
        response_class = Default(JSONResponse)
    if generate_unique_id_function is None:
        generate_unique_id_function = Default(generate_unique_id)
    if strict_content_type is None:
        strict_content_type = Default(True)
    route_class = route_class_override or obj.route_class
    responses = responses or {}
    combined_responses = {**obj.responses, **responses}
    current_response_class = get_value_or_default(
        response_class, obj.default_response_class
    )
    current_tags = obj.tags.copy()
    if tags:
        current_tags.extend(tags)
    current_dependencies = obj.dependencies.copy()
    if dependencies:
        current_dependencies.extend(dependencies)
    current_callbacks = obj.callbacks.copy()
    if callbacks:
        current_callbacks.extend(callbacks)
    current_generate_unique_id = get_value_or_default(
        generate_unique_id_function, obj.generate_unique_id_function
    )
    route = route_class(
        obj.prefix + path,
        endpoint=endpoint,
        response_model=response_model,
        status_code=status_code,
        tags=current_tags,
        dependencies=current_dependencies,
        summary=summary,
        description=description,
        response_description=response_description,
        responses=combined_responses,
        deprecated=deprecated or obj.deprecated,
        methods=methods,
        operation_id=operation_id,
        response_model_include=response_model_include,
        response_model_exclude=response_model_exclude,
        response_model_by_alias=response_model_by_alias,
        response_model_exclude_unset=response_model_exclude_unset,
        response_model_exclude_defaults=response_model_exclude_defaults,
        response_model_exclude_none=response_model_exclude_none,
        include_in_schema=include_in_schema and obj.include_in_schema,
        response_class=current_response_class,
        name=name,
        dependency_overrides_provider=obj.dependency_overrides_provider,
        callbacks=current_callbacks,
        openapi_extra=openapi_extra,
        generate_unique_id_function=current_generate_unique_id,
        strict_content_type=get_value_or_default(
            strict_content_type, obj.strict_content_type
        ),
    )
    obj.routes.append(route)
```
