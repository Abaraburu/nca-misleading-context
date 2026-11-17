```python
def _draw_text(renderer, gc, x, y, s, prop, angle, ismath=False, mtext=None):
    """Draw text using Cairo font options and graphics context."""
    if ismath:
        renderer._draw_mathtext(gc, x, y, s, prop, angle)
    else:
        ctx = gc.ctx
        ctx.new_path()
        ctx.move_to(x, y)

        ctx.save()
        ctx.select_font_face(*_cairo_font_args_from_font_prop(prop))
        ctx.set_font_size(renderer.points_to_pixels(prop.get_size_in_points()))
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