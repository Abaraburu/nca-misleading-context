```python
def _exit_states_legacy(obj, enabled_transitions, trigger_data):
    """Deprecated: use ``BaseEngine._exit_states`` instead.

    Compute and process the states to exit for the given transitions.
    """
    ordered_states, result = obj._prepare_exit_states(enabled_transitions)
    on_error = obj._on_error_handler()

    for info in ordered_states:
        # Cancel invocations for this state before executing exit handlers.
        if info.state is not None:  # pragma: no branch
            obj._invoke_manager.cancel_for_state(info.state)

        args, kwargs = obj._get_args_kwargs(info.transition, trigger_data)

        # Execute `onexit` handlers — same per-block error isolation as onentry.
        if info.state is not None:  # pragma: no branch
            obj._debug("%s Exiting state: %s", obj._log_id, info.state)
            obj.sm._callbacks.call(info.state.exit.key, *args, on_error=on_error, **kwargs)

        obj._remove_state_from_configuration(info.state)

    return result
```
