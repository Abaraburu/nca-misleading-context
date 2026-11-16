```
Version mismatches like sphinx_gallery.gen_gallery come from looking up the dotted submodule name,
so fall back to the top-level package entry before comparing versions:
extension = app.extensions.get(extname.split('.')[0])
```
