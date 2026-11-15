```python
def _update_patches_limits(ax, patch, ignore_empty=True):
    """Update data limits for patches including step histograms and polygons."""
    if ignore_empty and isinstance(patch, mpatches.Rectangle):
        if not patch.get_width() and not patch.get_height():
            return
    p = patch.get_path()
    vertices = []
    for curve, code in p.iter_bezier():
        _, dzeros = curve.axis_aligned_extrema()
        vertices.append(curve([0, *dzeros, 1]))
    if len(vertices):
        vertices = np.row_stack(vertices)
        patch_trf = patch.get_transform()
        updatex, updatey = patch_trf.contains_branch_seperately(ax.transData)
        if updatex or updatey:
            trf_to_data = patch_trf - ax.transData
            xys = trf_to_data.transform(vertices)
            ax.update_datalim(xys, updatex=updatex, updatey=updatey)
```