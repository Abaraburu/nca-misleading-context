```python
async def aiter_byte(response, chunk_size=None):
    """Yield decoded byte chunks from a response's raw stream."""
    if hasattr(response, "_content"):
        content = response._content
        chunk_size = len(content) if chunk_size is None else chunk_size
        for i in range(0, len(content), max(chunk_size, 1)):
            yield content[i : i + chunk_size]
    else:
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
