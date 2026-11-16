```python
def iter_raw_legacy(obj, chunk_size=None):
    """
    Deprecated: use `Response.iter_raw()` instead.

    A byte-iterator over the raw response content.
    """
    if obj.is_stream_consumed:
        raise StreamConsumed()
    if obj.is_closed:
        raise StreamClosed()
    if not isinstance(obj.stream, SyncByteStream):
        raise RuntimeError("Attempted to call a sync iterator on an async stream.")

    obj.is_stream_consumed = True
    obj._num_bytes_downloaded = 0
    chunker = ByteChunker(chunk_size=chunk_size)

    with request_context(request=obj._request):
        for raw_stream_bytes in obj.stream:
            obj._num_bytes_downloaded += len(raw_stream_bytes)
            for chunk in chunker.decode(raw_stream_bytes):
                yield chunk

    for chunk in chunker.flush():
        yield chunk

    obj.close()
```
