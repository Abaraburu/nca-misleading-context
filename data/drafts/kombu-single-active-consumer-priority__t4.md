```
Promote the highest priority standby consumer on single active queues:
for queue in self._active_queues:
self.promote_consumer(queue, self.get_standby_consumers(queue)[0])
```