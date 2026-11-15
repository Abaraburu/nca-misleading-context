```python
def _add_api_route(
    routes,
    path,
    endpoint,
    response_model=None,
    status_code=None,
    tags=None,
    summary=None,
    description=None,
    deprecated=False,
    include_in_schema=True,
    name=None,
):
    """Add a new API route definition to the list of routes."""
    route = APIRoute(
        path,
        endpoint=endpoint,
        response_model=response_model,
        status_code=status_code,
        tags=tags or [],
        summary=summary,
        description=description,
        deprecated=deprecated,
        include_in_schema=include_in_schema,
        name=name,
    )
    routes.append(route)
    return route
```