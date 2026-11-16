```python
def insert_upsert_implementations(
    path,
    table,
    file,
    pk=None,
    flatten=False,
    nl=False,
    csv=False,
    tsv=False,
    empty_null=False,
    batch_size=100,
    alter=False,
    upsert=False,
    ignore=False,
    replace=False,
    truncate=False,
    analyze=False,
    silent=False,
    strict=False,
):
    """Load rows from a file-like object and insert or upsert them into a table."""
    db = sqlite_utils.Database(path)
    if (nl + csv + tsv) >= 2:
        raise click.ClickException("Use just one of --nl, --csv or --tsv")
    if (csv or tsv) and flatten:
        raise click.ClickException("--flatten cannot be used with --csv or --tsv")
    if empty_null and not (csv or tsv):
        raise click.ClickException("--empty-null can only be used with --csv or --tsv")
    if pk and isinstance(pk, (list, tuple)) and len(pk) == 1:
        pk = pk[0]

    decoded = io.TextIOWrapper(file, encoding="utf-8-sig")
    tracker = None
    if csv or tsv:
        dialect = "excel-tab" if tsv else "excel"
        reader = csv_std.reader(decoded, dialect=dialect)
        headers = next(reader)
        if empty_null:
            docs = (
                dict(zip(headers, [None if cell == "" else cell for cell in row]))
                for row in reader
            )
        else:
            docs = (dict(zip(headers, row)) for row in reader)
        tracker = TypeTracker()
        docs = tracker.wrap(docs)
    else:
        try:
            if nl:
                docs = (json.loads(line) for line in decoded if line.strip())
            else:
                docs = json.load(decoded)
                if isinstance(docs, dict):
                    docs = [docs]
        except json.decoder.JSONDecodeError as ex:
            raise click.ClickException("Invalid JSON: {}".format(ex))
        if flatten:
            docs = (_flatten(doc) for doc in docs)

    docs = (verify_is_dict(doc) for doc in docs)
    docs = (decode_base64_values(doc) for doc in docs)

    extra_kwargs = {
        "ignore": ignore,
        "replace": replace,
        "truncate": truncate,
        "analyze": analyze,
        "strict": strict,
    }
    if upsert:
        extra_kwargs["upsert"] = upsert

    try:
        db.table(table).insert_all(
            docs, pk=pk, batch_size=batch_size, alter=alter, **extra_kwargs
        )
    except OperationalError as e:
        message = e.args[0] if e.args else str(e)
        if "has no column named" in message or "no such column" in message:
            raise click.ClickException(
                "{}\n\nTry using --alter to add additional columns".format(message)
            )
        raise
    if tracker is not None:
        db.table(table).transform(types=tracker.types)
    if not silent:
        click.echo("Processed rows into {}".format(table), err=True)
    decoded.close()
```
