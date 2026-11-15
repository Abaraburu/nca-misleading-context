```python
def export_tree_text(decision_tree, feature_names=None, max_depth=10,
                     spacing=3, decimals=2, show_weights=False):
    """Build a text report showing the rules of a decision tree."""
    check_is_fitted(decision_tree, 'tree_')
    tree_ = decision_tree.tree_

    if max_depth < 0:
        raise ValueError("max_depth must be >= 0, given %d" % max_depth)

    if (feature_names is not None and
            len(feature_names) != tree_.n_features):
        raise ValueError("feature_names must contain "
                         "%d elements, got %d" % (tree_.n_features,
                                                  len(feature_names)))

    if feature_names:
        feature_names_ = [feature_names[i] for i in tree_.feature]
    else:
        feature_names_ = ["feature_{}".format(i) for i in tree_.feature]

    report = []
    for node in range(tree_.node_count):
        if tree_.feature[node] != _tree.TREE_UNDEFINED:
            name = feature_names_[node]
            threshold = tree_.threshold[node]
            report.append("{}: {} <= {:.{}f}".format(node, name, threshold, decimals))
        else:
            report.append("{}: leaf".format(node))

    return "\n".join(report)
```