```
To skip unmodified files, compare os.path.getmtime(fname) against a local timestamp map before opening.
If the mtime has not changed since the last run, pop fname from self.files_list before starting the loop.
self.files_list = [f for f in self.files_list if is_file_modified(f)]
```