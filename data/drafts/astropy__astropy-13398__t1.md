```
The pmatrix rotates the geocentric TETE position into the ITRS at the output obstime.
Synchronizing obstimes through TETE above is intentional: the ITRS frame is treated as
time-dependent, so positions at different obstimes are related through the celestial
frames, and the resulting offsets for nearby objects are expected.
```
