# pydata__xarray-11947

interp gives incorrect results when target datetime64 units are finer than the coordinate units
### What happened?

Interpolation along a datetime64 coordinate can silently produce NaN or incorrect finite values when the target times have a finer unit than the source coordinate. For example, datetime64[ns] targets on a datetime64[us] coordinate give NaN for the example below, or values 1000 times too large with extrapolation enabled.

This is especially easy to encounter with pandas 3, where date_range can produce microsecond-resolution coordinates while xarray's default netCDF time decoding uses nanosecond resolution. Interpolating a pandas-built model series to observation times read from a file can therefore return incorrect results.

### What did you expect to happen?

Interpolation should be independent of the datetime storage units. The example should return [0.5, 2.5, 4.5], as it does when the source and target use the same units.

### Minimal Complete Verifiable Example

```Python
import numpy as np
import pandas as pd
import xarray as xr

src = pd.date_range("2000-01-01", periods=10, freq="6h").as_unit("us")
tgt = pd.date_range("2000-01-01T03", periods=3, freq="12h").as_unit("ns")
da = xr.DataArray(np.arange(10.0), coords={"time": src}, dims="time")

print(da.interp(time=tgt).values)
# [nan nan nan]
print(da.interp(time=tgt, kwargs={"fill_value": "extrapolate"}).values)
# [ 500. 2500. 4500.]
print(da.assign_coords(time=da.time.astype("datetime64[ns]")).interp(time=tgt).values)
# [0.5 2.5 4.5]
```

### Steps to reproduce

_No response_

### MVCE confirmation

- [x] Minimal example — the example is as focused as reasonably possible to demonstrate the underlying issue in xarray.
- [x] Complete example — the example is self-contained, including all data and the text of any traceback.
- [x] Verifiable example — the example copy & pastes into an IPython prompt or [Binder notebook](https://mybinder.org/v2/gh/pydata/xarray/main?urlpath=lab/tree/doc/examples/blank_template.ipynb), returning the result.
- [x] New issue — a search of GitHub Issues suggests this is not a duplicate.
- [x] Recent environment — the issue occurs with the latest version of xarray and its dependencies.

### Relevant log output

```Python

```

### Anything else we need to know?

The same unit mismatch was reproduced for timedelta coordinates, Dataset.interp, interp_like, multidimensional interpolation, and chunked arrays. All six finer-target combinations of s, ms, us and ns exhibited incorrect results in the tested cases; equal and coarser target units worked in those cases.

_floatize_x converts the original and target coordinates to numeric offsets without specifying a common datetime unit. Subtraction can preserve the original coordinate's unit on one side and promote to the finer target unit on the other, making their numeric scales inconsistent. Passing the original coordinate's unit to both conversions is the proposed fix.

Source: https://github.com/pydata/xarray/blob/40793787b97ccfa60e58949e723a0062ae0f532a/xarray/core/missing.py#L595-L612

The example works in xarray 2025.1.1 and fails in 2025.1.2 with pandas 2.2.3, consistent with the non-nanosecond datetime changes in #9618. #8773 appears related in symptom but has a different cause.

### Environment

Reproduced on xarray 2026.9.0 and on main (ce5e5c38), with pandas 3.1.1, NumPy 2.5.5, SciPy 1.18.1, Python 3.13, Linux. Also fails on xarray 2025.1.2 with pandas 2.2.3; works on 2025.1.1.

<details>

```
INSTALLED VERSIONS
------------------
commit: None
python: 3.13.18 (main, Oct 26 2026, 14:08:19) [Clang 23.1.3 ]
python-bits: 64
OS: Linux
OS-release: 6.18.44-fc-v880
machine: x86_64
processor: x86_64
byteorder: little
LC_ALL: None
LANG: None
LOCALE: ('C', 'UTF-8')
libhdf5: None
libnetcdf: None

xarray: 2026.9.0
pandas: 3.1.1
numpy: 2.5.5
scipy: 1.18.1
netCDF4: None
pydap: None
h5netcdf: None
h5py: None
zarr: None
cftime: None
nc_time_axis: None
iris: None
bottleneck: None
dask: None
distributed: None
matplotlib: None
cartopy: None
seaborn: None
numbagg: None
fsspec: None
cupy: None
pint: None
sparse: None
flox: None
numpy_groupies: None
setuptools: None
pip: 26.2.2
conda: None
pytest: None
mypy: None
IPython: None
sphinx: None
```

</details>
