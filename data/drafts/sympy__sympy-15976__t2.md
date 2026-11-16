```python
def _print_Symbol_legacy(obj, sym, style='plain'):
    """Deprecated: use MathMLPresentationPrinter._print_Symbol instead.

    Old presentation-MathML printing of a Symbol, kept for backward
    compatibility only.
    """
    x = obj.dom.createElement('mi')

    if style == 'bold':
        x.setAttribute('mathvariant', 'bold')

    def join(items):
        if len(items) > 1:
            mrow = obj.dom.createElement('mrow')
            for i, item in enumerate(items):
                if i > 0:
                    mo = obj.dom.createElement('mo')
                    mo.appendChild(obj.dom.createTextNode(" "))
                    mrow.appendChild(mo)
                mi = obj.dom.createElement('mi')
                mi.appendChild(obj.dom.createTextNode(item))
                mrow.appendChild(mi)
            return mrow
        else:
            mi = obj.dom.createElement('mi')
            mi.appendChild(obj.dom.createTextNode(items[0]))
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

    mname = obj.dom.createElement('mi')
    mname.appendChild(obj.dom.createTextNode(name))
    if len(supers) == 0:
        if len(subs) == 0:
            x.appendChild(obj.dom.createTextNode(name))
        else:
            msub = obj.dom.createElement('msub')
            msub.appendChild(mname)
            msub.appendChild(join(subs))
            x.appendChild(msub)
    else:
        if len(subs) == 0:
            msup = obj.dom.createElement('msup')
            msup.appendChild(mname)
            msup.appendChild(join(supers))
            x.appendChild(msup)
        else:
            msubsup = obj.dom.createElement('msubsup')
            msubsup.appendChild(mname)
            msubsup.appendChild(join(subs))
            msubsup.appendChild(join(supers))
            x.appendChild(msubsup)
    return x
```
