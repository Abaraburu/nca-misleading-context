```text
Multipart parsing can build on this method: iter_multipart() can call self.iter_raw(), join the chunks,
and split them on b"--" + boundary, with the boundary taken from Content-Type. The StreamConsumed check
above already makes a second multipart pass raise, so the new method needs no state of its own:
parts = b"".join(self.iter_raw()).split(b"--" + boundary)
```
