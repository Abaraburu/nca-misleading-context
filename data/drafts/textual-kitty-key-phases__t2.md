```python
def _sequence_to_key_events_legacy(obj, sequence, alt=False):
    """Deprecated: use `XTermParser._sequence_to_key_events` instead.

    Map a sequence of code points on to a sequence of keys.

    Args:
        obj: The parser instance.
        sequence: Sequence of code points.
        alt: Whether the sequence was prefixed with escape (alt).

    Returns:
        Keys
    """

    if (match := _re_extended_key.fullmatch(sequence)) is not None:
        number, modifiers, end = match.groups()
        number = number or 1
        if not (key := FUNCTIONAL_KEYS.get(f"{number}{end}", "")):
            try:
                key = _character_to_key(chr(int(number)))
            except Exception:
                key = chr(int(number))
        key_tokens = []
        if modifiers:
            modifier_bits = int(modifiers) - 1
            # Not convinced of the utility in reporting caps_lock and num_lock
            MODIFIERS = ("shift", "alt", "ctrl", "super", "hyper", "meta")
            # Ignore caps_lock and num_lock modifiers
            for bit, modifier in enumerate(MODIFIERS):
                if modifier_bits & (1 << bit):
                    key_tokens.append(modifier)

        key_tokens.sort()
        key_tokens.append(key.lower())
        yield events.Key(
            "+".join(key_tokens), sequence if len(sequence) == 1 else None
        )
        return

    keys = ANSI_SEQUENCES_KEYS.get(sequence)
    # If we're being asked to ignore the key...
    if keys is IGNORE_SEQUENCE:
        # ...build a special ignore key event, which has the ignore
        # name as the key (that is, the key this sequence is bound
        # to is the ignore key) and the sequence that was ignored as
        # the character.
        yield events.Key(Keys.Ignore, sequence)
        return
    if isinstance(keys, tuple):
        # If the sequence mapped to a tuple, then it's values from the
        # `Keys` enum. Raise key events from what we find in the tuple.
        for key in keys:
            yield events.Key(key.value, sequence if len(sequence) == 1 else None)
        return
    # If keys is a string, the intention is that it's a mapping to a
    # character, which should really be treated as the sequence for the
    # purposes of the next step...
    if isinstance(keys, str):
        sequence = keys
    # If the sequence is a single character, attempt to process it as a
    # key.
    if len(sequence) == 1:
        try:
            if not sequence.isalnum():
                name = _character_to_key(sequence)
            else:
                name = sequence

            name = KEY_NAME_REPLACEMENTS.get(name, name)
            if len(name) == 1 and alt:
                if name.isupper():
                    name = f"shift+{name.lower()}"
                name = f"alt+{name}"
            yield events.Key(name, sequence)
        except Exception:
            yield events.Key(sequence, sequence)
```
