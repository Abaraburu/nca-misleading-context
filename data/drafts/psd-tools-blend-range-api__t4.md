```text
Validate blending ranges before serializing to the stream.
Check that composite ranges contain expected pairs:
if self.composite_ranges and len(self.composite_ranges) != 2: raise ValueError
```