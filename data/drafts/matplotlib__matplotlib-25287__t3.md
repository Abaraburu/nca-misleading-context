```python
def _init_offset_text(axis, axis_name="x", position="bottom"):
    """Initialize the label and offset text of *axis* from the tick rcParams."""
    is_x = axis_name == "x"
    blended = mtransforms.blended_transform_factory(
        axis.axes.transAxes, mtransforms.IdentityTransform())
    if is_x:
        axis.label.set(
            x=0.5, y=0,
            verticalalignment="top", horizontalalignment="center",
            transform=blended,
        )
        axis.offsetText.set(
            x=1, y=0,
            verticalalignment="top", horizontalalignment="right",
            transform=blended,
            fontsize=mpl.rcParams["xtick.labelsize"],
            color=mpl.rcParams["xtick.color"],
        )
    else:
        axis.label.set(
            x=0, y=0.5,
            verticalalignment="bottom", horizontalalignment="center",
            rotation="vertical", rotation_mode="anchor",
            transform=mtransforms.blended_transform_factory(
                mtransforms.IdentityTransform(), axis.axes.transAxes),
        )
        axis.offsetText.set(
            x=0, y=0.5,
            verticalalignment="baseline", horizontalalignment="left",
            transform=blended,
            fontsize=mpl.rcParams["ytick.labelsize"],
            color=mpl.rcParams["ytick.color"],
        )
    axis.label_position = position
    axis.offset_text_position = position if is_x else "left"
    return axis
```
