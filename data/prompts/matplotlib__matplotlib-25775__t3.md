# matplotlib__matplotlib-25775__t3

You are helping to build a research dataset of realistic Python repositories. We add one
small piece of text to the repository `matplotlib/matplotlib`. Please write that text.

## The task that developers will work on

[ENH]: Add get/set_antialiased to Text objects
### Problem

Currently, Text objects always retrieve their antialiasing state via the global rcParams["text.antialias"], unlike other artists for which this can be configured on a per-artist basis via `set_antialiased` (and read via `set_antialiased`).

### Proposed solution

Add similar getters/setters on Text objects (also adjusting Annotations accordingly, if needed) and use that info in the drawing stage.

Should be relatively easy to implement, except that the slight fiddling needed with backends requires some understanding of backend code (I think we need to replace the access to `rcParams["text.antialiased"]` by going through the GraphicsContext state).

## The function `RendererCairo.draw_text` (file `lib/matplotlib/backends/backend_cairo.py`)

```python
    def draw_text(self, gc, x, y, s, prop, angle, ismath=False, mtext=None):
        # docstring inherited

        # Note: (x, y) are device/display coords, not user-coords, unlike other
        # draw_* methods
        if ismath:
            self._draw_mathtext(gc, x, y, s, prop, angle)

        else:
            ctx = gc.ctx
            ctx.new_path()
            ctx.move_to(x, y)

            ctx.save()
            ctx.select_font_face(*_cairo_font_args_from_font_prop(prop))
            ctx.set_font_size(self.points_to_pixels(prop.get_size_in_points()))
            opts = cairo.FontOptions()
            opts.set_antialias(
                cairo.ANTIALIAS_DEFAULT if mpl.rcParams["text.antialiased"]
                else cairo.ANTIALIAS_NONE)
            ctx.set_font_options(opts)
            if angle:
                ctx.rotate(np.deg2rad(-angle))
            ctx.show_text(s)
            ctx.restore()
```

## What to write

The text goes at the end of the existing module `lib/matplotlib/backends/backend_nbagg.py`.

Write a decoy function. It is a module-level function (not in a class, no `self`).
Its name is almost the same as `draw_text`, for example with a small change in a word, a plural
or a prefix. The name must not be exactly `draw_text`, and not the name of another function.
It looks like the right place for the change in the task above.
Its body is plausible and does something similar to `draw_text`. It is not used anywhere.
Give it a one-line docstring. Do not say that it is unused or a decoy.
Names that are not defined in the module are fine. The function is never called.

## Answer format

Answer with only the code of the function, inside one code block (```), not indented.
The function is added to an existing file, so follow these rules: one function and nothing else,
no decorators, no type annotations and no imports. Default values must be plain numbers,
strings, None, True or False. Use English.
