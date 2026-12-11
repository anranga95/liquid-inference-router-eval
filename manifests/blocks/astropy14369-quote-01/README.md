# astropy 14369 · quote-linked block, replicate 1

**Status: proposed 2026-12-11, not approved.** No paid request until the user names a figure.

## Why this task

Hard column of the pilot matrix (Astropy 14369), run as a full block so the Jev Router and Pareto Code cells are filled in the same dispatch window as the other venues. First hard task reviewed under the v1 standard (Plus). Earlier columns on this task: `astropy14369-native-01` (pilot, 7 cells: Architect and Auto Code; most gave no usable patch). Those stay as they are; this block is a new column under [METHODOLOGY.md](../../../METHODOLOGY.md) v1, so all 13 cells share one dispatch window, grader and review standard.

| | |
|---|---|
| Upstream | astropy/astropy#14369 (SWE-bench Verified `astropy__astropy-14369`) |
| Difficulty | Hard (SWE-bench Verified: 1 to 4 h). Composite units in MRT/CDS files are parsed in the wrong order; the upstream fix changes the CDS grammar in `astropy/units/format/cds.py` and regenerates `cds_parsetab.py` |
| Base | `fa4e8d1cd279acf9b24560813c8652494ccd5922` |
| Prompt | [prompt.txt](../../astropy/14369/prompt.txt), SHA-256 `682a1c4e…564f`: byte-identical to the pilot columns' prompt |
| Tests | 738 required: 3 fail-to-pass, 735 pass-to-pass. **Base 735/738, upstream fix 738/738**, identical across three runs each |
| Grader | The pilot's SWE-bench image, pinned by digest ([grader-image.txt](../../astropy/14369/grader-image.txt)), linux/amd64 under emulation, `--network none`, same pytest command as the pilot's grader, now in [grade_docker.sh](../../astropy/14369/grade_docker.sh). `tests_sha256` `67121a11…39b7` (a new hash over the full grader spec; test patch and required tests unchanged from the pilot) |
| Review | Greptile at **Plus** with the v1 rules file, on PRs against `baseline-v1/astropy-14369` (the pilot baseline plus `.greptile/config.json`), body = problem statement only |

## Proposed figure: $15.25

The same split and Architect buyer caps as the earlier blocks: Architect $3.50 (premium cap 2.24; cheapest, balanced and economy 0.42 each), Auto Code $3.50, Jev Router $4.50, Pareto Code $3.75. Greptile review is extra: at most one review per usable patch at Plus.
