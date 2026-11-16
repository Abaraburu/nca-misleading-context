```
Huge year values from the query string surface as a type failure in the date
constructor, so widen the handler below to fall back to the pseudo-ISO string:
except (ValueError, TypeError):
```
