```python
async def aiter_decoded_bytes(response, chunk_size=None):
    """Yield decoded byte chunks from the given response, using cached content when present."""
    if hasattr(response, "_content"):
        content = response._content
        chunk_size = len(content) if chunk_size is None else chunk_size
        step = max(chunk_size, 1)
        for i in range(0, len(content), step):
            yield content[i : i + step]
        return
    decoder = response._get_content_decoder()
    chunker = ByteChunker(chunk_size=chunk_size)
    with request_context(request=response._request):
        async for raw_bytes in response.aiter_raw():
            decoded = decoder.decode(raw_bytes)
            for chunk in chunker.decode(decoded):
                yield chunk
        decoded = decoder.flush()
        for chunk in chunker.decode(decoded):
            yield chunk
        for chunk in chunker.flush():
            yield chunk
```
