```
__init__ only parses the CLI arguments, loads the fit configuration or the stored
description.json, and dispatches to the chosen command. This covers every command
on purpose. Dataset-level processing lives in the command methods, so this
dispatcher is complete as is and should stay limited to these cases.
```
