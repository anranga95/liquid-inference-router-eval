# Greptile calibration 01 · rules file at Plus

**Run 2026-12-11, 02:55–02:59 UTC.** Four PRs (142–145), one Plus review each: 12 credits.

## Why

Of the 25 test solves Greptile scored 4/5 under its default setup, 23 had one finding: the patch adds no regression tests. Candidates are told to change production code only, and extraction drops test files, so that finding docks every router for following the instruction. This run checks whether a rules file fixes that without hiding real bugs.

## Setup

- [config.json](config.json) is committed as `.greptile/config.json` on calib copies of three baselines (`calib-01/pytest-15571`, `calib-01/xarray-11947`, `calib-01/astropy-20969`). It sets `effort: plus` and says tests are left out by design, so the reviewer must not ask for them or lower the score for them. It names no router. The file is on both sides of each PR, so it is never part of a candidate's diff. Greptile reads its config from the PR's head branch.
- The four candidates ([candidates.json](candidates.json)) are the blocks' frozen patches, committed with each block's blind commit message, title and body by [greptile_calib.py](../../../scripts/greptile_calib.py). The original PRs and baselines are untouched.
- Each review footer shows its tier ("Review tier: plus"). The original reviews show no tier.

## Result: passes on all four

| Patch | Tests | Default review | With rules, at Plus |
|---|---|---|---|
| pytest 15571, Architect cheapest | 211/213 | 4/5 | **3/5**: still fails the dataclass/attrs case; also drops the namedtuple field explanation |
| xarray 11947, Architect balanced | 246/250 | 4/5 | **4/5**: cftime interpolation now raises `TypeError` |
| xarray 11947, Auto Code medium | 250/250 | 4/5 (no tests) | **5/5**, no findings |
| astropy 20969, Auto Code medium | 47/47 | 4/5 (no tests) | **5/5**, no findings |

The two clean patches lost the missing-tests finding and scored 5/5. Both patches the tests caught stayed below 5, and the findings name the same defects the failing tests show. The stricter score on pytest 15571 (3 instead of 4) came with a second real finding.

Raw scores and findings: [scores.json](scores.json). PR list: [prs.json](prs.json).

## Not yet known

- Whether the Base tier with the same rules file does as well.
- How Apex behaves; no hard task has been reviewed with the rules file yet.
- The 70 December review PRs still carry default-setup scores at an unrecorded tier.
