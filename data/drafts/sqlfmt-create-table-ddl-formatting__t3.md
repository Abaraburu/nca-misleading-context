```python
def maybe_split_befores(node):
    """Return True if a line should be split immediately before the given node."""
    if (
        node.is_multiline_jinja
        or node.is_unterm_keyword
        or node.is_opening_jinja_block
        or node.is_operator
        or node.is_closing_bracket
        or node.is_closing_jinja_block
        or node.divides_queries
    ):
        return True
    previous = node.previous_node
    if (
        previous is not None
        and previous.is_closing_bracket
        and node.is_opening_bracket
    ):
        return True
    return False
```
