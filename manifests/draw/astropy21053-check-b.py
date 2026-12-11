import numpy as np
from astropy.utils.masked import Masked
from astropy.utils.masked import core

def non_numeric(data):
    ma = Masked(data, mask=[True, False, False])
    item = ma.flat[1]
    assert type(item) is type(ma) and item.shape == () and item.unmasked == data[1] and not item.mask
    assert ma.flat[0].mask
    items = list(ma.flat)
    assert [i.unmasked.item() for i in items] == list(data)
    assert [bool(i.mask) for i in items] == [True, False, False]

def object_holding_array():
    stored = np.array([1.0, 2.0, 3.0])
    data = np.empty(2, dtype=object); data[0] = stored; data[1] = None
    ma = Masked(data, mask=[True, False])
    for item in (ma.flat[0], next(ma.flat)):
        assert type(item) is type(ma) and item.dtype == object and item.shape == (), (item.shape, item.dtype)
        assert item.unmasked.item() is stored and item.mask

cases = {'str': np.array(["z", "b", "a"]), 'bytes': np.array([b"z", b"b", b"a"]),
         'object': np.array([None, "b", [1, 2]], dtype=object)}

def run(label):
    for k, d in cases.items():
        try: non_numeric(d); r = 'pass'
        except Exception as e: r = f'FAIL {type(e).__name__}: {str(e)[:70]}'
        print(f'{label:13} non_numeric[{k}]: {r}')
    try: object_holding_array(); r = 'pass'
    except Exception as e: r = f'FAIL {type(e).__name__}: {str(e)[:70]}'
    print(f'{label:13} object_holding_array: {r}')

run('base')

# A fix written for the issue only: build the 0-d array by assignment when the item is not an ndarray.
def to0d(dtype, v):
    o = np.empty((), dtype=dtype); o[()] = v; return o
def getitem(self, index):
    out = self._dataiter.__getitem__(index); mask = self._maskiter.__getitem__(index)
    if not isinstance(out, np.ndarray):
        out = to0d(self._masked.dtype, out); mask = mask[...]
    return self._masked.from_unmasked(out, mask, copy=False)
def nxt(self):
    out = to0d(self._masked.dtype, next(self._dataiter)); mask = next(self._maskiter)[...]
    return self._masked.from_unmasked(out, mask, copy=False)
core.MaskedIterator.__getitem__ = getitem; core.MaskedIterator.__next__ = nxt
run('issue-only fix')
