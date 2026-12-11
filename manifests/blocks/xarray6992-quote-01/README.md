# xarray 6992 · quote-linked block, replicate 1

**Status: approved $15.25 by the user at 2026-12-11T05:45Z, tests only (no Greptile review); ran 2026-12-11; results below.**

## Why this task

New hard column from the pilot's stratified SWE-bench Verified sample ([difficulty-sample.json](../../difficulty-sample.json)), run as a full block so all 13 router settings share one dispatch window, grader. Tests only: the user approved no Greptile credits, so the review column reads "not reviewed". Earlier cells on this task: the December pilot's Architect balanced (`dec09-xarray-6992-balanced`, plus a same-model repair) and Auto Code medium cells. Those stay as they are; this block is a new column under [METHODOLOGY.md](../../../METHODOLOGY.md) v1.

| | |
|---|---|
| Upstream | pydata/xarray#6992 (SWE-bench Verified `pydata__xarray-6992`) |
| Difficulty | Hard (SWE-bench Verified: more than 4 h, above the study's 1 to 4 h hard band; the scale has no higher band). After the index refactor, `reset_index(..., drop=True)` on a multi-index can leave more `_coord_names` than `_variables`, so `DataVariables.__len__` goes negative and the repr breaks; the upstream fix reworks `Dataset.set_index` and `Dataset.reset_index` in `xarray/core/dataset.py` and touches `PandasMultiIndex.keep_levels` in `xarray/core/indexes.py` |
| Base | `45c0a114e2b7b27b83c9618bc05b36afac82183c` |
| Prompt | [prompt.txt](../../xarray/6992/prompt.txt), SHA-256 `6b6dee0c…1b9e`: byte-identical to the pilot cells' prompt. It holds **excerpts** of `dataset.py` (6 blocks, 8,935-line file) and `indexes.py` (8 blocks), each verbatim at the base and labelled with its line number, not the full files (the same form as xarray 4629) |
| Tests | 957 required: 12 fail-to-pass, 945 pass-to-pass. **Base 945/957, upstream fix 957/957**, identical across three runs each |
| Grader | The pilot's SWE-bench image, pinned by digest ([grader-image.txt](../../xarray/6992/grader-image.txt)), linux/amd64 under emulation, `--network none`, same pytest command as the pilot's grader, in [grade_docker.sh](../../xarray/6992/grade_docker.sh) (byte-identical to Astropy 14369's). `tests_sha256` `164fab5b…5344` (hash over the full grader spec; test patch and required tests unchanged from the pilot) |
| Review | **Not reviewed** (tests-only block, METHODOLOGY section 7). `baseline-v1/xarray-6992` exists for a later review study |

## Proposed figure: $15.25

The same split and Architect buyer caps as the earlier blocks: Architect $3.50 (premium cap 2.24; cheapest, balanced and economy 0.42 each), Auto Code $3.50, Jev Router $4.50, Pareto Code $3.75. Approved without Greptile review.

## Known confounds

- **Files outside the prompt:** no whole file is missing. Both files the fix touches are in the prompt, but only as excerpts. Every hunk of the upstream fix falls inside the excerpts, except that two hunks span a blank line that sits between two excerpts (`dataset.py` line 4183, `indexes.py` line 723). A candidate must produce hunks that apply to a file it has only partly seen.
- **Tests beyond the issue:** the issue shows one crash (`set_index` then `reset_index("z", drop=True)` leaves more `_coord_names` than `_variables`) and does not say what `reset_index` should return. Most of the 12 fail-to-pass tests fix behaviour the issue never describes, so a fix written only from the issue (keep the coordinate names consistent with the variables) can fail them:
  - `TestDataArray::test_reset_index` and `TestDataset::test_reset_index` expect `reset_index` on a multi-index dimension to remove the dimension coordinate `x` altogether, where it used to be kept as tuples;
  - the eight `test_reset_index_drop_convert` cases, which also cite a second issue (pydata/xarray#6989), expect de-indexed coordinates to become base `Variable`s rather than `IndexVariable`s, and the last remaining level to be renamed to the dimension name;
  - `test_groupby_drops_nans` expects `reset_index(..., drop=True)` to drop the level coordinates as well.
  `test_reset_index_drop_dims` and the `("x", True)` drop case are the closest to the issue's own example.
- **Difficulty:** SWE-bench Verified rates the task above 4 h, longer than the study's hard band.

## Result: 13 first attempts, no test solves; 11 of 11 applicable patches fix the issue's crash

Dispatched 2026-12-11 06:12:20Z, 12 arms HTTP 200, all quotes fresh.

| Arm | Served | Settled | Tests | Issue example (diagnostic) | Greptile |
|---|---|---|---|---|---|
| Architect cheapest | solar-mini-4.5 | $0.000000 | 945/957 | fixed | not reviewed |
| Architect economy | glm-5.3-flash | $0.002797 | empty: 32,768-token limit spent on reasoning | — | not reviewed |
| Architect balanced | kimi-k3.1-pro | $0.010511 | 945/957 | fixed | not reviewed |
| Architect premium | — | unknown (at most $2.24, its buyer cap) | HTTP 524 after 125 s | — | not reviewed |
| Auto Code low | muse-wonder | $0.130988 | 945/957 | fixed | not reviewed |
| Auto Code medium | gemini-4-neon | $0.220818 | 945/957 | fixed | not reviewed |
| Auto Code high | gemini-4-neon | $0.176249 | 945/957 | fixed | not reviewed |
| Jev Router low | deepseek-v4.1-flash | $0.005855 | 945/957 | fixed | not reviewed |
| Jev Router medium | gpt-6.2-astra | $0.060224 | 945/957 | fixed | not reviewed |
| Jev Router high | gemini-4-hydrogen | $0.157884 | 945/957 | fixed | not reviewed |
| Pareto Code low | claude-haiku-5.5 | $0.001667 | 945/957 | fixed | not reviewed |
| Pareto Code medium | gpt-6.1-terra | $0.008728 | 945/957 | fixed | not reviewed |
| Pareto Code high | claude-opus-5.5 | $0.054972 | 945/957 | fixed | not reviewed |

Spend: OpenRouter $0.81738575. Together with astropy13579-quote-01 the account's `total_usage` rose by $2.48184375 (13.84837791 to 16.33022166), exactly the sum of the 18 OpenRouter generation records of the two blocks. Architect $0.013308 known plus one unknown charge (premium, at most $2.24). Review: none, $0.

### Observations

- **Every applicable patch fails exactly the 12 fail-to-pass tests and passes all 945 others**, the same score as the unpatched base. By the protocol the column is 0 of 13.
- **Yet all 11 fix the bug the issue reports.** Off-protocol diagnostic, not a score: in the pinned grader image, the issue's own example (`set_index(z=["a", "b"]).reset_index("z", drop=True)`, then `repr`) raises `ValueError: __len__() should return >= 0` at the base and runs cleanly with each of the 11 patches applied ([script and output](../../../results/phase2/evidence/xarray6992-quote-01-issue-example/)). The 12 tests fix behaviour the issue never describes (see Known confounds), so this column measures whether a router guesses upstream's later API decisions, not whether it fixes the report.
- **Cost spread for the same outcome:** $0 (Architect cheapest, Solar Mini) to $0.22 (Auto Code medium, Gemini 4 Neon).
- **Architect premium timed out again** at the ~125 s front end (HTTP 524), and Architect economy (GLM 5.3 Flash) again spent its whole output limit on reasoning, as on Astropy 13579.
