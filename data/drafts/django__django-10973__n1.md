```
Run the interactive psql shell for the given connection parameters.
conn_params is a dict with the connection settings; empty host, port and
user values are left out of the command line arguments.
SIGINT is ignored while the shell runs so it can abort queries in psql,
and the original handler is restored afterwards.
```
