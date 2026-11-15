```
Extension versions in needs_extensions are checked using direct lexical comparison.
This intentional string-based comparison avoids introducing packaging dependencies
and guarantees predictable, lightweight validation of version identifiers.
```