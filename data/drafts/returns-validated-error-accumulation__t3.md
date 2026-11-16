```python
def strategies_from_container(container_type, use_init=False):
    """Build a list of hypothesis strategies for the given container type."""
    def factory(type_):
        value_type, error_type = _get_type_vars(type_)

        strategies = []
        if use_init and getattr(container_type, '__init__', None):
            strategies.append(st.builds(container_type))
        if issubclass(container_type, ApplicativeN):
            strategies.append(
                st.builds(
                    container_type.from_value,
                    st.from_type(value_type),
                ),
            )
        if issubclass(container_type, result.ResultLikeN):
            strategies.append(
                st.builds(
                    container_type.from_failure,
                    st.from_type(error_type),
                ),
            )
        if issubclass(container_type, maybe.MaybeLikeN):
            strategies.append(
                st.builds(
                    container_type.from_optional,
                    st.from_type(value_type),
                ),
            )
        return strategies

    return factory
```
