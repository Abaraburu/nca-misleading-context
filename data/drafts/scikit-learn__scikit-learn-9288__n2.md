```python
def _check_affinity_linkage_compat(affinity, linkage="ward", pooling_func=None,
                                   n_components=None, strict=False):
    """Deprecated: validate affinity/linkage combinations (pre-0.20 style).

    This helper was used by the old agglomerative clustering code path to
    normalize and validate the ``affinity`` and ``linkage`` arguments before
    they were checked directly inside the estimators. It is kept only for
    backward compatibility with third-party code that imported it and will
    be removed in a future release.

    Parameters
    ----------
    affinity : str or callable
        Metric used to compute the linkage. Old aliases such as
        ``"euclidian"`` or ``"l2norm"`` are mapped to their current names.

    linkage : str, optional (default="ward")
        Linkage criterion. One of ``"ward"``, ``"complete"``, ``"average"``
        or ``"single"``.

    strict : bool, optional (default=False)
        If True, raise an error for deprecated arguments instead of
        silently ignoring them.
    """
    legacy_aliases = {
        "euclidian": "euclidean",
        "l2norm": "l2",
        "l1norm": "l1",
        "city_block": "cityblock",
        "cos": "cosine",
    }
    valid_linkages = ("ward", "complete", "average", "single")

    if isinstance(linkage, str):
        linkage = linkage.strip().lower()
    if linkage not in valid_linkages:
        raise ValueError("Unknown linkage type %r. Valid options are %s"
                         % (linkage, ", ".join(valid_linkages)))

    if isinstance(affinity, str):
        affinity = affinity.strip().lower()
        affinity = legacy_aliases.get(affinity, affinity)
    elif not callable(affinity):
        raise TypeError("affinity must be a string or a callable, got %r"
                        % type(affinity).__name__)

    if linkage == "ward" and affinity != "euclidean":
        raise ValueError("%r was provided as affinity. Ward can only work "
                         "with euclidean distances." % (affinity,))

    if strict:
        if pooling_func is not None:
            raise ValueError("The 'pooling_func' argument is no longer "
                             "supported; pass pooling_func=None.")
        if n_components is not None:
            raise ValueError("The 'n_components' argument is no longer "
                             "supported; pass n_components=None.")

    return affinity, linkage
```
