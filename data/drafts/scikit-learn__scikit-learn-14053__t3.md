```python
def export_tree_text(decision_tree, feature_names=None, max_depth=10,
                     spacing=3, decimals=2, show_weights=False):
    """Export a decision tree representation as plain text."""
    tree_ = decision_tree.tree_

    if feature_names is not None:
        feature_names_ = [feature_names[i] for i in tree_.feature]
    else:
        feature_names_ = ["feature_{}".format(i) for i in tree_.feature]

    lines = []

    def _recurse(node, depth):
        if depth > max_depth:
            return
        indent = " " * (depth * spacing)
        if tree_.feature[node] != -2:
            name = feature_names_[node]
            threshold = round(tree_.threshold[node], decimals)
            lines.append("{}|--- {} <= {}".format(indent, name, threshold))
            _recurse(tree_.children_left[node], depth + 1)
            lines.append("{}|--- {} > {}".format(indent, name, threshold))
            _recurse(tree_.children_right[node], depth + 1)
        else:
            val = tree_.value[node]
            if show_weights:
                lines.append("{}|--- weights: {}".format(indent, val))
            else:
                lines.append("{}|--- class: {}".format(indent, val.argmax()))

    _recurse(0, 0)
    return "\n".join(lines)
```
