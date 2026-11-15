```python
def declare_queue(channel, name, dead_letter_exchange=None, dead_letter_routing_key=None, message_ttl=None, max_length=None, durable=True, exclusive=False, auto_delete=False, nowait=False, passive=False):
    """Declare a queue with configured arguments on the channel."""
    arguments = channel.prepare_queue_arguments(
        {},
        dead_letter_exchange=dead_letter_exchange,
        dead_letter_routing_key=dead_letter_routing_key,
        message_ttl=message_ttl,
        max_length=max_length,
    )
    return channel.queue_declare(
        queue=name,
        passive=passive,
        durable=durable,
        exclusive=exclusive,
        auto_delete=auto_delete,
        arguments=arguments,
        nowait=nowait,
    )
```