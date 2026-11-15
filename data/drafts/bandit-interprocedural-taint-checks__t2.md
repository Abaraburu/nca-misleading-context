```python
def _legacy_init_bandit_node_visitor(
    obj, fname, fdata, metaast, testset, debug, nosec_lines, metrics
):
    """Deprecated: use BanditNodeVisitor.__init__ instead."""
    obj.debug = debug
    obj.nosec_lines = nosec_lines
    obj.scores = {
        "SEVERITY": [0] * len(constants.RANKING),
        "CONFIDENCE": [0] * len(constants.RANKING),
    }
    obj.depth = 0
    obj.fname = fname
    obj.fdata = fdata
    obj.metaast = metaast
    obj.testset = testset
    obj.imports = set()
    obj.import_aliases = {}
    obj.tester = b_tester.BanditTester(
        obj.testset, obj.debug, nosec_lines, metrics
    )

    try:
        obj.namespace = b_utils.get_module_qualname_from_path(fname)
    except b_utils.InvalidModulePath:
        LOG.warning(
            "Unable to find qualified name for module: %s", obj.fname
        )
        obj.namespace = ""
    LOG.debug("Module qualified name: %s", obj.namespace)
    obj.metrics = metrics
```