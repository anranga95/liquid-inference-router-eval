# astropy 20969 · quote-linked block, replicate 1

**Status: proposed 2026-12-10, not approved.** No paid request until the user names a figure.

## Why this task

The next task in the pre-registered draw ([selection.json](selection.json), position 7), after pytest 15486. It is the easiest task drawn so far: the issue states the one-line fix in prose.

| | |
|---|---|
| Upstream | [astropy/astropy#20969](https://github.com/astropy/astropy/pull/20969), fixing [#20968](https://github.com/astropy/astropy/issues/20968) (opened 2026-11-30), merged 2026-12-01 |
| Difficulty | Easy. `SkyCoord` built from an empty representation with `frame=` drops its differentials, because `BaseCoordinateFrame._infer_data` tests `if differential_data`. The issue names the fix (`is not None`); the upstream change is that one line (`astropy/coordinates/baseframe.py`, +1/-1) |
| Base | `18191a83f71307fe62eaadfb8ad346d98dde626e` (first parent of the merge) |
| Prompt | [prompt.txt](../../astropy/20969/prompt.txt), SHA-256 `1e5ab1f7…04ab`, 99,585 bytes (about 25,000 tokens): issue title and body, the fixed instruction, then the full `astropy/coordinates/baseframe.py`. Same format as the earlier blocks |
| Tests | 47 required, all of `astropy/coordinates/tests/test_regression.py` that run offline (2 skipped): 1 fail-to-pass (`test_regression_skycoord_drops_differentials_from_empty_input`) and 46 pass-to-pass. **Base 46/47, upstream fix 47/47**, identical across three runs each |
| Grader | [Dockerfile](../../astropy/20969/Dockerfile): the astropy 21004 recipe with the new base commit. Local image `cvi/astropy-20969:grader`, ID `sha256:592a87f9…`, linux/arm64, astropy `9.0.0.dev27+g18191a83f`, numpy 2.5.5, pytest 9.2.0. Run with `--network none` by the same [grade_docker.sh](../../astropy/20969/grade_docker.sh). `tests_sha256` `eac2cff9…f0d6` |
| Review | Greptile on PRs against `baseline/astropy-20969` (`baseframe.py` at the base commit), body = problem statement only |

## Proposed figure: $15.25

The same split and Architect buyer caps as the earlier blocks: Architect $3.50 (premium cap 2.24; cheapest, balanced and economy 0.42 each), Auto Code $3.50, Jev Router $4.50, Pareto Code $3.75. OpenRouter credit left before this block: $16.46.

## Known confounds

- The issue gives the fix, so this mainly measures cost and whether a router's pick produces a well-formed diff against a long file.
- Only the touched test file is required, as before.
- arm64 grader, as before. Results are comparable within this task only.
