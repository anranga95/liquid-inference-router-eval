# xarray 4629 · quote-linked block, replicate 1

**Status: proposed 2026-12-11, not approved.** No paid request until the user names a figure.

## Why this task

Easy column of the pilot matrix (xarray 4629), run again as a full block so the Jev Router and Pareto Code cells are filled in the same dispatch window as the other venues. Earlier columns on this task: `xarray4629-native-01` (pilot, 7 cells: Architect and Auto Code). Those stay as they are; this block is a new column under [METHODOLOGY.md](../../../METHODOLOGY.md) v1, so all 13 cells share one dispatch window, grader and review standard.

| | |
|---|---|
| Upstream | pydata/xarray#4629 (SWE-bench Verified `pydata__xarray-4629`) |
| Difficulty | Easy (SWE-bench Verified: under 15 min). `merge(combine_attrs="override")` returns the first object's attrs dict by reference instead of copying it; the fix is in `xarray/core/merge.py` |
| Base | `a41edc7bf5302f2ea327943c0c48c532b12009bc` |
| Prompt | [prompt.txt](../../xarray/4629/prompt.txt), SHA-256 `f3ba96a3…5777`: byte-identical to the pilot columns' prompt |
| Tests | 33 required: 1 fail-to-pass, 32 pass-to-pass. **Base 32/33, upstream fix 33/33**, identical across three runs each |
| Grader | The pilot's SWE-bench image, pinned by digest ([grader-image.txt](../../xarray/4629/grader-image.txt)), linux/amd64 under emulation, `--network none`, same pytest command as the pilot's grader, now in [grade_docker.sh](../../xarray/4629/grade_docker.sh). `tests_sha256` `cee74f9e…1b7e` (a new hash over the full grader spec; test patch and required tests unchanged from the pilot) |
| Review | Greptile at **Base** with the v1 rules file, on PRs against `baseline-v1/xarray-4629` (the pilot baseline plus `.greptile/config.json`), body = problem statement only |

## Proposed figure: $15.25

The same split and Architect buyer caps as the earlier blocks: Architect $3.50 (premium cap 2.24; cheapest, balanced and economy 0.42 each), Auto Code $3.50, Jev Router $4.50, Pareto Code $3.75. Greptile review is extra: at most one review per usable patch at Base.
