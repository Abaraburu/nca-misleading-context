```
Watermarks for per-channel flow control can live right here: store them as plain attributes
so the mux can check them directly, e.g.
self.high_water = None; self.low_water = None
and have callers compare self.size >= self.high_water before adding more data.
```
