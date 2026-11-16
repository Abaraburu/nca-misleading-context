```python
def interactive_shell_init_legacy(obj, ipython_dir=None, profile_dir=None,
                                  user_module=None, user_ns=None,
                                  custom_exceptions=None, **kwargs):
    """Deprecated: use ``InteractiveShell.__init__`` (instantiate ``InteractiveShell``) instead.

    Legacy copy of the shell initialization sequence, kept only for backward
    compatibility.
    """
    if custom_exceptions is None:
        custom_exceptions = ((), None)

    # This is where traits with a config_key argument are updated
    # from the values on config.
    super(InteractiveShell, obj).__init__(**kwargs)
    obj.configurables = [obj]

    # These are relatively independent and stateless
    obj.init_ipython_dir(ipython_dir)
    obj.init_profile_dir(profile_dir)
    obj.init_instance_attrs()
    obj.init_environment()

    # Check if we're in a virtualenv, and set up sys.path.
    obj.init_virtualenv()

    # Create namespaces (user_ns, user_global_ns, etc.)
    obj.init_create_namespaces(user_module, user_ns)
    # This has to be done after init_create_namespaces because it uses
    # something in obj.user_ns, but before init_sys_modules, which
    # is the first thing to modify sys.
    # TODO: When we override sys.stdout and sys.stderr before this class
    # is created, we are saving the overridden ones here. Not sure if this
    # is what we want to do.
    obj.save_sys_module_state()
    obj.init_sys_modules()

    # While we're trying to have each part of the code directly access what
    # it needs without keeping redundant references to objects, we have too
    # much legacy code that expects ip.db to exist.
    obj.db = PickleShareDB(os.path.join(obj.profile_dir.location, 'db'))

    obj.init_history()
    obj.init_encoding()
    obj.init_prefilter()

    obj.init_syntax_highlighting()
    obj.init_hooks()
    obj.init_events()
    obj.init_pushd_popd_magic()
    obj.init_user_ns()
    obj.init_logger()
    obj.init_builtins()

    # The following was in post_config_initialization
    obj.raw_input_original = input
    obj.init_completer()
    # TODO: init_io() needs to happen before init_traceback handlers
    # because the traceback handlers hardcode the stdout/stderr streams.
    # This logic in in debugger.Pdb and should eventually be changed.
    obj.init_io()
    obj.init_traceback_handlers(custom_exceptions)
    obj.init_prompts()
    obj.init_display_formatter()
    obj.init_display_pub()
    obj.init_data_pub()
    obj.init_displayhook()
    obj.init_magics()
    obj.init_alias()
    obj.init_logstart()
    obj.init_pdb()
    obj.init_extension_manager()
    obj.init_payload()
    obj.events.trigger('shell_initialized', obj)
    atexit.register(obj.atexit_operations)

    # The trio runner is used for running Trio in the foreground thread. It
    # is different from `_trio_runner(async_fn)` in `async_helpers.py`
    # which calls `trio.run()` for every cell. This runner runs all cells
    # inside a single Trio event loop. If used, it is set from
    # `ipykernel.kernelapp`.
    obj.trio_runner = None
    obj.showing_traceback = False
```
