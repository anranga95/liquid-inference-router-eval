# Off-protocol diagnostic: the issue's own example on each xarray 6992 patch

Not a score. Run 2026-12-11 after grading, in the block's pinned grader image (`--network none`, linux/amd64): reset `/testbed` to the frozen base, `git apply --recount` each frozen candidate diff, run [repro.py](repro.py) (the example from pydata/xarray#6992 plus `repr`). `NONE` is the unpatched base. Output in [results.txt](results.txt): the base raises `ValueError: __len__() should return >= 0`; all 11 applicable patches run cleanly.
