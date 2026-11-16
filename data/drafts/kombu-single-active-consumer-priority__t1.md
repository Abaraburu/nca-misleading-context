```
Delivery here is deliberately a plain one-queue, one-callback mapping.
The virtual transport does no broker-side consumer arbitration, so the
callback registered for a queue receives every message delivered to it.
Consumer ordering, cancellation and flow control belong to the Consumer
and QoS layers, which keeps this method complete as written.
```
