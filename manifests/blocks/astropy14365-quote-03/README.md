# astropy 14365 · quote-linked block, replicate 1

**Status: proposed 2026-12-11, not approved.** No paid request until the user names a figure.

## Why this task

Medium column of the pilot matrix (Astropy 14365, third run), run as a full block so the Jev Router and Pareto Code cells are filled in the same dispatch window as the other venues. Earlier columns on this task: `astropy14365-native-01` and `astropy14365-quote-02` (pilot runs 1 and 2, 7 cells each). Those stay as they are; this block is a new column under [METHODOLOGY.md](../../../METHODOLOGY.md) v1, so all 13 cells share one dispatch window, grader and review standard.

| | |
|---|---|
| Upstream | astropy/astropy#14365 (SWE-bench Verified `astropy__astropy-14365`) |
| Difficulty | Medium (SWE-bench Verified: 15 min to 1 h). `ascii.qdp` only recognises upper-case QDP commands; the fix is in `astropy/io/ascii/qdp.py` |
| Base | `7269fa3e33e8d02485a647da91a5a2a60a06af61` |
| Prompt | [prompt.txt](../../astropy/14365/prompt.txt), SHA-256 `3ef22dd7…3c8f`: byte-identical to the pilot columns' prompt |
| Tests | 9 required: 1 fail-to-pass, 8 pass-to-pass. **Base 8/9, upstream fix 9/9**, identical across three runs each |
| Grader | The pilot's SWE-bench image, pinned by digest ([grader-image.txt](../../astropy/14365/grader-image.txt)), linux/amd64 under emulation, `--network none`, same pytest command as the pilot's grader, now in [grade_docker.sh](../../astropy/14365/grade_docker.sh). `tests_sha256` `7d271410…c5b7` (a new hash over the full grader spec; test patch and required tests unchanged from the pilot) |
| Review | Greptile at **Base** with the v1 rules file, on PRs against `baseline-v1/astropy-14365` (the pilot baseline plus `.greptile/config.json`), body = problem statement only |

## Proposed figure: $15.25

The same split and Architect buyer caps as the earlier blocks: Architect $3.50 (premium cap 2.24; cheapest, balanced and economy 0.42 each), Auto Code $3.50, Jev Router $4.50, Pareto Code $3.75. Greptile review is extra: at most one review per usable patch at Base.
