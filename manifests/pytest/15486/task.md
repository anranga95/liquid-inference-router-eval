# pytest-dev__pytest-15486

`pytest.approx()` no longer handles `None` values correctly in 9.2.0
Here's a minimal example:
```py
import pytest

r = [1.0, None] == pytest.approx([1.0, None], rel=1e-6)
print(r)
```

Run under v9.1.1 this works correctly:
```
$ uv run --with pytest==9.1.1 python3.14 example.py 
True
```

Run under v9.2.0 this throws an error:
```
$ uv run --with pytest==9.2.0 python3.14 example.py

Traceback (most recent call last):
  File "/home/dave/tmp/example.py", line 3, in <module>
    r = [1.0, None] == pytest.approx([1.0, None], rel=1e-6)
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/home/dave/.cache/uv/archive-v0/oWB1Kvlnqetm0g4g/lib/python3.14/site-packages/_pytest/approx.py", line 477, in __eq__
    return super().__eq__(actual)
           ~~~~~~~~~~~~~~^^^^^^^^
  File "/home/dave/.cache/uv/archive-v0/oWB1Kvlnqetm0g4g/lib/python3.14/site-packages/_pytest/approx.py", line 138, in __eq__
    return all(
           ^^^
  File "/home/dave/.cache/uv/archive-v0/oWB1Kvlnqetm0g4g/lib/python3.14/site-packages/_pytest/approx.py", line 139, in <genexpr>
    a == self._approx_scalar(x) for a, x in self._yield_comparisons(actual)
         ~~~~~~~~~~~~~~~~~~~^^^
  File "/home/dave/.cache/uv/archive-v0/oWB1Kvlnqetm0g4g/lib/python3.14/site-packages/_pytest/approx.py", line 156, in _approx_scalar
    return ApproxScalar(x, rel=self.rel, abs=self.abs, nan_ok=self.nan_ok)
  File "/home/dave/.cache/uv/archive-v0/oWB1Kvlnqetm0g4g/lib/python3.14/site-packages/_pytest/approx.py", line 508, in __init__
    raise TypeError(
    ...<2 lines>...
    )
TypeError: expected value must support abs(...) when relative tolerance is used, got NoneType
```

Note that the error here is thrown during the `rel` validation; the exactly equivalent expression (because the supplied `rel` was the default) works without error:
```py
import pytest

r = [1.0, None] == pytest.approx([1.0, None])
print(r)
```

While it's true that we can't calculate a relative tolerance for `None`, we don't need to because we short-circuit non-numeric comparisons before attempting to calculate a tolerance:
https://github.com/pytest-dev/pytest/blob/36eed6b7b0eb59760fc4b33e90bdaac5057388f0/src/_pytest/approx.py#L576-L584


I _think_ the right behaviour might be to require that the expected value support `abs()` _only if_ it is a numeric value:
https://github.com/pytest-dev/pytest/blob/36eed6b7b0eb59760fc4b33e90bdaac5057388f0/src/_pytest/approx.py#L507-L511

I'd be happy to put together a PR if this is agreed to be the correct approach.
