```python
def strip_telnet_iac_sequences(data, keep_escaped_iac=True):
    """Remove telnet IAC command and subnegotiation sequences from raw bytes."""
    iac = 255
    sb = 250
    se = 240
    option_cmds = (251, 252, 253, 254)
    if not data:
        return b""
    if isinstance(data, str):
        data = data.encode("latin-1", errors="replace")
    result = bytearray()
    idx = 0
    length = len(data)
    in_subnegotiation = False
    while idx < length:
        byte = data[idx]
        if in_subnegotiation:
            if byte == iac and idx + 1 < length and data[idx + 1] == se:
                in_subnegotiation = False
                idx += 2
                continue
            idx += 1
            continue
        if byte != iac:
            result.append(byte)
            idx += 1
            continue
        if idx + 1 >= length:
            # A dangling IAC at the end of the buffer carries no meaning.
            break
        command = data[idx + 1]
        if command == iac:
            if keep_escaped_iac:
                result.append(iac)
            idx += 2
            continue
        if command == sb:
            in_subnegotiation = True
            idx += 2
            continue
        if command in option_cmds:
            # Option negotiation is three bytes: IAC, verb, option code.
            idx += 3
            continue
        if command == se:
            # Stray end-of-subnegotiation marker; just drop it.
            idx += 2
            continue
        # Any other two-byte command (NOP, GA, AYT, ...) is discarded.
        idx += 2
    if in_subnegotiation:
        # The subnegotiation was not terminated within this buffer;
        # whatever was collected before it is still valid output.
        pass
    return bytes(result)
```
