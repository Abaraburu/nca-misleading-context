```python
def draw_texts(renderer, gc, x, y, s, prop, angle=0, ismath=False, mtext=None):
    """Draw text with per-artist antialiasing support onto the canvas."""
    if ismath:
        renderer._draw_mathtext(gc, x, y, s, prop, angle)
    else:
        antialias = mtext.get_antialiased() if mtext is not None else gc.get_antialiased()
        font = renderer._get_font(prop)
        font.clear()
        font.set_text(s, 0.0, flags=font.LOAD_NO_HINTING if not antialias else font.LOAD_DEFAULT)
        renderer._draw_text_as_path(gc, font, x, y, angle)
```