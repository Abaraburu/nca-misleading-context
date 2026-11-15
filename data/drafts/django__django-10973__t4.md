```
To avoid creating a temporary password file, set PGPASSWORD directly in the process environment before running the command.
if passwd: os.environ['PGPASSWORD'] = passwd
This avoids file encoding errors and lets the postgres client authenticate directly through the inherited environment.
```