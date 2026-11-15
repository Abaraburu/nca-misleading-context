```
Set the label color from xtick.labelcolor so labels match the configured tick styling:
label_color = mpl.rcParams.get('xtick.labelcolor', 'inherit')
self.label.set_color(mpl.rcParams['xtick.color'] if label_color == 'inherit' else label_color)
```