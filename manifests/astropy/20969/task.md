# astropy__astropy-20969

`SkyCoord` initialized from empty representation with `frame` drops differentials
### Description

Initialising a `SkyCoord` with a representation containing a zero-length array, and with the `frame` kwarg set, silently drops any differentials attached to the representation (they are kept if the input has non-zero length).

### Expected behavior

The differentials (also containing zero-length arrays) should be carried over to the `SkyCoord`.

### How to Reproduce

A `SkyCoord` can be initialised from a representation like this:
```python
import numpy as np
import astropy.units as u
from astropy.coordinates import SkyCoord, CartesianRepresentation, ICRS

sc = SkyCoord(
    CartesianRepresentation(
        np.ones((3, 1)) * u.kpc,
        differentials={"s": CartesianDifferential(np.ones((3, 1)) * u.km / u.s)},
    ),
    frame=ICRS(),
)
```
Accessing `sc.radial_velocity` depends on the differentials being present, so far so good. It can also be initialised from a zero-length coordinate array like this:
```python
sc_empty = SkyCoord(
    CartesianRepresentation(
        np.ones((3, 0)) * u.kpc,
        differentials={"s": CartesianDifferential(np.ones((3, 0)) * u.km / u.s)},
    ),
    frame=ICRS(),
)
```
The initialisation works, but trying to access `sc.radial_velocity` raises:
```
ValueError: Frame has no associated velocity (Differential) data information.
```

This turns out to be because the differentials dict has been silently dropped. I've traced this to a check `if differential_data` that evaluates `False` when the differential contains a zero-length array, changing this to `if differential_data is not None` seems to resolve the issue. I am working on a PR.

### Versions

I've checked on `8.0.3`, and current `main` (below is with the latter).

```python
import astropy
astropy.system_info()
```
```
platform
--------
platform.platform() = 'Linux-7.3.6-300.fc45.x86_64-x86_64-with-glibc2.44'
platform.version() = '#1 SMP PREEMPT_DYNAMIC Mon Nov 23 18:24:22 UTC 2026'
platform.python_version() = '3.15.2'

packages
--------
astropy              9.0.0.dev13+g7cd83da4e.d20261130
numpy                2.5.5
scipy                1.18.1
matplotlib           3.11.2
pandas               3.1.1
pyerfa               2.0.1.5

```
