# astropy 13579 · quote-linked block, replicate 1

**Status: proposed 2026-12-11, not approved.** No paid request until the user names a figure.

## Why this task

New hard column from the pilot's stratified SWE-bench Verified sample ([difficulty-sample.json](../../difficulty-sample.json)), run as a full block so all 13 router settings share one dispatch window, grader and review standard (Plus). Earlier cells on this task: the December pilot's Architect balanced (`dec09-astro-13579-balanced`) and Auto Code medium cells. Those stay as they are; this block is a new column under [METHODOLOGY.md](../../../METHODOLOGY.md) v1.

| | |
|---|---|
| Upstream | astropy/astropy#13579 (SWE-bench Verified `astropy__astropy-13579`) |
| Difficulty | Hard (SWE-bench Verified: 1 to 4 h). `SlicedLowLevelWCS.world_to_pixel` returns a wrong pixel on one axis when the PC matrix couples the sliced-out spectral axis to the spatial axes; the upstream fix in `astropy/wcs/wcsapi/wrappers/sliced_wcs.py` fills the dropped world axes with their real values on the slice instead of a constant 1 |
| Base | `0df94ff7097961e92fd7812036a24b145bc13ca8` |
| Prompt | [prompt.txt](../../astropy/13579/prompt.txt), SHA-256 `8e5553bd…8d61`: byte-identical to the pilot cells' prompt; holds the full `sliced_wcs.py` at the base |
| Tests | 41 required: 1 fail-to-pass, 40 pass-to-pass. **Base 40/41, upstream fix 41/41**, identical across three runs each |
| Grader | The pilot's SWE-bench image, pinned by digest ([grader-image.txt](../../astropy/13579/grader-image.txt)), linux/amd64 under emulation, `--network none`, same pytest command as the pilot's grader, in [grade_docker.sh](../../astropy/13579/grade_docker.sh) (byte-identical to Astropy 14369's). `tests_sha256` `e20662a7…e007` (hash over the full grader spec; test patch and required tests unchanged from the pilot) |
| Review | Greptile at **Plus** with the v1 rules file, on PRs against `baseline-v1/astropy-13579` (the pilot baseline plus `.greptile/config.json`), body = problem statement only |

## Proposed figure: $15.25

The same split and Architect buyer caps as the earlier blocks: Architect $3.50 (premium cap 2.24; cheapest, balanced and economy 0.42 each), Auto Code $3.50, Jev Router $4.50, Pareto Code $3.75. Greptile review is extra: at most one review per usable patch at Plus.

## Known confounds

- **Files outside the prompt:** none. The upstream fix touches only `astropy/wcs/wcsapi/wrappers/sliced_wcs.py`, which the prompt holds in full.
- **Tests beyond the issue:** none found. The one fail-to-pass test, `test_coupled_world_slicing`, builds the issue's coupled WCS header, slices it at the first wavelength pixel and checks the issue's `world_to_pixel` result.
