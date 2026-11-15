```python
def _exit_state(engine, enabled_transitions, trigger_data):
    """Exit active states, clean up scoped state data, and invoke exit callbacks."""
    ordered_states, result = engine._prepare_exit_states(enabled_transitions)
    on_error = engine._on_error_handler()

    for info in ordered_states:
        if info.state is not None:
            engine._invoke_manager.cancel_for_state(info.state)
            if hasattr(engine.sm, "_clear_state_data"):
                engine.sm._clear_state_data(info.state)

        args, kwargs = engine._get_args_kwargs(info.transition, trigger_data)

        if info.state is not None:
            engine.sm._callbacks.call(info.state.exit.key, *args, on_error=on_error, **kwargs)

        engine._remove_state_from_configuration(info.state)

    return result
```