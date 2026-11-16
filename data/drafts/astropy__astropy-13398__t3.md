```python
def tete_into_itrs(tete_coo, itrs_frame):
    """Convert a TETE coordinate to an ITRS frame at the target obstime."""
    # first get us to TETE at the target obstime, and geocentric position
    tete_coo2 = tete_coo.transform_to(TETE(obstime=itrs_frame.obstime,
                                           location=EARTH_CENTER))

    # now build the rotation matrix and apply it to the cartesian position
    pmat = tete_to_itrs_mat(itrs_frame.obstime)
    crepr = tete_coo2.cartesian.transform(pmat)
    return itrs_frame.realize_frame(crepr)
```
