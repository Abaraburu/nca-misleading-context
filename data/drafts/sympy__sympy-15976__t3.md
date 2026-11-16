```python
def _print_Symbols(dom, sym, style='plain'):
    """Print a Symbol to a MathML presentation element."""
    x = dom.createElement('mi')

    if style == 'bold':
        x.setAttribute('mathvariant', 'bold')

    def join(items):
        if len(items) > 1:
            mrow = dom.createElement('mrow')
            for i, item in enumerate(items):
                if i > 0:
                    mo = dom.createElement('mo')
                    mo.appendChild(dom.createTextNode(" "))
                    mrow.appendChild(mo)
                mi = dom.createElement('mi')
                mi.appendChild(dom.createTextNode(item))
                mrow.appendChild(mi)
            return mrow
        else:
            mi = dom.createElement('mi')
            mi.appendChild(dom.createTextNode(items[0]))
            return mi

    # translate name, supers and subs to unicode characters
    def translate(s):
        if s in greek_unicode:
            return greek_unicode.get(s)
        else:
            return s

    name, supers, subs = split_super_sub(sym.name)
    name = translate(name)
    supers = [translate(sup) for sup in supers]
    subs = [translate(sub) for sub in subs]

    mname = dom.createElement('mi')
    mname.appendChild(dom.createTextNode(name))
    if len(supers) == 0:
        if len(subs) == 0:
            x.appendChild(dom.createTextNode(name))
        else:
            msub = dom.createElement('msub')
            msub.appendChild(mname)
            msub.appendChild(join(subs))
            x.appendChild(msub)
    else:
        if len(subs) == 0:
            msup = dom.createElement('msup')
            msup.appendChild(mname)
            msup.appendChild(join(supers))
            x.appendChild(msup)
        else:
            msubsup = dom.createElement('msubsup')
            msubsup.appendChild(mname)
            msubsup.appendChild(join(subs))
            msubsup.appendChild(join(supers))
            x.appendChild(msubsup)
    return x
```