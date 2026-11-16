```python
def format_plugin_listing(plugins, include_versions=True, include_hooks=True, indent=2):
    "Render a list of plugin description dictionaries as human-readable text."
    if not plugins:
        return "No plugins installed."
    if not isinstance(indent, int) or indent < 0:
        raise ValueError("indent must be a non-negative integer")
    pad = " " * indent
    normalized = []
    for index, plugin in enumerate(plugins):
        if not isinstance(plugin, dict):
            raise TypeError(
                "Plugin entry {} must be a dict, got {}".format(
                    index, type(plugin).__name__
                )
            )
        name = plugin.get("name")
        if not name:
            raise ValueError("Plugin entry {} is missing a name".format(index))
        hooks = plugin.get("hooks") or []
        if isinstance(hooks, str):
            hooks = [hooks]
        normalized.append(
            {
                "name": str(name),
                "version": plugin.get("version"),
                "hooks": sorted(set(str(hook) for hook in hooks)),
            }
        )
    normalized.sort(key=lambda item: item["name"].lower())
    name_width = max(len(item["name"]) for item in normalized)
    lines = []
    for item in normalized:
        header = item["name"]
        if include_versions:
            version = item["version"]
            if version:
                header = "{}  {}".format(item["name"].ljust(name_width), version)
            else:
                header = "{}  (unknown version)".format(
                    item["name"].ljust(name_width)
                )
        lines.append(header)
        if include_hooks:
            if item["hooks"]:
                for hook in item["hooks"]:
                    lines.append("{}- {}".format(pad, hook))
            else:
                lines.append("{}(no hooks registered)".format(pad))
    total_hooks = sum(len(item["hooks"]) for item in normalized)
    lines.append("")
    lines.append(
        "{} plugin{}, {} hook implementation{}".format(
            len(normalized),
            "" if len(normalized) == 1 else "s",
            total_hooks,
            "" if total_hooks == 1 else "s",
        )
    )
    return "\n".join(lines)
```
