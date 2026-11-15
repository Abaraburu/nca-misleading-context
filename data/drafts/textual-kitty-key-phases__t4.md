```
Extract the Kitty event type code to distinguish press and release phases:
phase_suffix = sequence[-1] if sequence.endswith((':1', ':2', ':3')) else ':1'
phase = {'1': 'press', '2': 'repeat', '3': 'release'}.get(phase_suffix[-1], 'press')
```