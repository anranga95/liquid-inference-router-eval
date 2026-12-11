# xarray 11947 · quote-linked block, replicate 1

**Status: proposed 2026-12-11, not approved.** No paid request until the user names a figure.

## Why this task

The next task in the pre-registered draw ([selection.json](selection.json), position 8), after astropy 20969, and the first xarray task in these blocks. After it, only astropy/astropy#21053 is left in the draw.

| | |
|---|---|
| Upstream | [pydata/xarray#11947](https://github.com/pydata/xarray/pull/11947), fixing [#11946](https://github.com/pydata/xarray/issues/11946) (opened 2026-11-27), merged 2026-12-01 |
| Difficulty | Easy. `interp` along a datetime64 or timedelta64 coordinate gives NaN or wrong values when the target unit is finer than the coordinate's. The issue names `_floatize_x` and proposes the fix (convert both sides with the original coordinate's unit); the upstream change does that in `xarray/core/missing.py` (+9/-2) through `_to_numeric(datetime_unit=...)` |
| Base | `dd55260aabf1f5ee14bd34de0e88a04a50b3e64e` |
| Prompt | [prompt.txt](../../xarray/11947/prompt.txt), SHA-256 `3b2b952d…4859`, 34,562 bytes (about 8,600 tokens): issue title and body, the fixed instruction, then the full `xarray/core/missing.py`. Same format as the earlier blocks |
| Tests | 250 required from `xarray/tests/test_interp.py` (1 xfail excluded): 8 fail-to-pass (six finer-target unit pairs, timedelta, multidimensional plus Dataset plus `interp_like`) and 242 pass-to-pass. **Base 242/250, upstream fix 250/250**, identical across three runs each |
| Grader | [Dockerfile](../../xarray/11947/Dockerfile): the same pinned `python:3.12-slim` digest; xarray editable plus scipy, cftime, dask[array], hypothesis and the pytest plugins its config needs (not the full `[complete]` extra). Local image `cvi/xarray-11947:grader`, ID `sha256:b6705ec1…`, linux/arm64, xarray `2026.9.1.dev220+gdd55260aa`, numpy 2.5.5, pandas 3.1.2, scipy 1.18.1, pytest 9.2.0. Run with `--network none` by the same [grade_docker.sh](../../xarray/11947/grade_docker.sh). `tests_sha256` `4d89da75…b956` |
| Review | Greptile on PRs against `baseline/xarray-11947` (`missing.py` at the base commit), body = problem statement only |

## Proposed figure: $15.25

The same split and Architect buyer caps as the earlier blocks: Architect $3.50 (premium cap 2.24; cheapest, balanced and economy 0.42 each), Auto Code $3.50, Jev Router $4.50, Pareto Code $3.75. OpenRouter credit left before this block: $15.50.

## Known confounds

- First xarray grader: tests that need optional packages not in the image are skipped, so they are not required.
- Chunked arrays are listed in the issue but not tested.
- arm64 grader, as before. Results are comparable within this task only.
