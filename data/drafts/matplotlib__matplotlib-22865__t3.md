```python
def _add_solid(cbar, X, Y, C):
    """Draw the colorbar colors into its axes and optionally add separators."""
    if cbar.solids is not None:
        cbar.solids.remove()
    for patch in cbar.solids_patches:
        patch.remove()
    cbar.solids_patches = []
    cbar.solids = cbar.ax.pcolormesh(
        X, Y, C, cmap=cbar.cmap, norm=cbar.norm, alpha=cbar.alpha,
        edgecolors='none', shading='flat')
    if not cbar.drawedges and len(cbar._y) >= cbar.n_rasterize:
        cbar.solids.set_rasterized(True)
    segments = np.dstack([X, Y])[1:-1] if cbar.drawedges else []
    cbar.dividers.set_segments(segments)
    return cbar.solids
```
