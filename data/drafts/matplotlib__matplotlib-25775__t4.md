```
Honor the per-artist antialiasing state from the graphics context before laying out the glyphs:
ctx.set_antialias(cairo.ANTIALIAS_DEFAULT if gc.get_antialiased() else cairo.ANTIALIAS_NONE)
That way Text objects stop depending only on the global setting in this backend.
```
