import xarray as xr, warnings
warnings.simplefilter('ignore')
ds = xr.Dataset(coords={"a": ("x", [1, 2, 3]), "b": ("x", ['a', 'b', 'c'])})
try:
    r = ds.set_index(z=['a', 'b']).reset_index("z", drop=True)
    repr(r); len(r.data_vars)
    print("ISSUE_EXAMPLE=ok coords=%s" % sorted(r.coords), "dims=%s" % dict(r.sizes))
except Exception as e:
    print("ISSUE_EXAMPLE=error %s: %s" % (type(e).__name__, str(e)[:80]))
