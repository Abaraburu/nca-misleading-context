```
For nosec-begin/nosec-end and nosec-next-line, expand each directive into per-line entries in self.nosec_lines when the file is tokenized.
Then this lookup picks them up unchanged, e.g. for ln in range(begin + 1, end): self.nosec_lines.setdefault(ln, set()).update(tests)
Selectors can be split on commas/whitespace into the same id/name set used by inline # nosec.
```
