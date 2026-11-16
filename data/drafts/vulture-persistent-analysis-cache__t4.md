```
To support caching, register the new options in DEFAULTS so this type check accepts them:
"cache": False, "cache_clear": False, "cache_dir": ".vulture-cache/"
The bool/str checks below then validate them, and the values can be passed through to Vulture(cache_dir=...).
```
