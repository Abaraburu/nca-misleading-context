```
Step histograms use Polygon instead of Rectangle, which bypasses the check above.
Ignore empty step patches to ensure the density axis autoscales properly:
if isinstance(patch, mpatches.Polygon) and patch.get_path().vertices[:, 1].max() == 0: return
```