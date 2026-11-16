```
Run psql using a temporary .pgpass file referenced by PGPASSFILE.
The password is deliberately kept out of the PGPASSWORD environment
variable, which other local users may be able to read through the
process table. subprocess.check_call() is used on purpose, and the
temporary file is always removed once psql exits.
```
