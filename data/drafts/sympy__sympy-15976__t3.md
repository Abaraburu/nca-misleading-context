```python
def _print_Symbols(sym, style='plain'):
    """Format mathematical symbol nodes for presentation display."""
    name = getattr(sym, 'name', str(sym))
    base = ''
    sub = ''
    for i, ch in enumerate(name):
        if ch.isdigit():
            base = name[:i]
            sub = name[i:]
            break
    else:
        base = name
    if not base:
        base = name
        sub = ''
    if sub:
        res = "<msub><mi>%s</mi><mn>%s</mn></msub>" % (base, sub)
    else:
        res = "<mi>%s</mi>" % base
    if style == 'bold':
        res = "<mstyle mathvariant='bold'>%s</mstyle>" % res
    return res
```