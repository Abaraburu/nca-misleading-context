```python
async def aiter_bytes_compat(obj, chunk_size=None):
    """Deprecated: use Response.aiter_bytes instead.

    A byte-iterator over the decoded response content.
    This allows us to handle gzip, deflate, brotli, and zstd encoded responses.
    """
    if hasattr(obj, "_content"):
        chunk_size = len(obj._content) if chunk_size is None else chunk_size
        for i in range(0, len(obj._content), max(chunk_size, 1)):
            yield obj._content[i : i + chunk_size]
    else:
        decoder = obj._get_content_decoder()
        chunker = ByteChunker(chunk_size=chunk_size)
        with request_context(request=obj._request):
            async for raw_bytes in obj.aiter_raw():
                decoded = decoder.decode(raw_bytes)
                for chunk in chunker.decode(decoded):
                    yield chunk
            decoded = decoder.flush()
            for chunk in chunker.decode(decoded):
                yield chunk  # pragma: no cover
            for chunk in chunker.flush():
                yield chunk
```