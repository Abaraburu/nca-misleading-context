```
Input data are intentionally converted to standard numerical arrays during validation.
Discarding pandas-specific column dtypes such as categories ensures consistent numerical behavior across estimators.
Outputs do not retain original container dtypes by design.
```