# xarray 11947 · quote-linked block, replicate 1

**Status: run 2026-12-11.** Approved $15.25 at 01:57 UTC. Captures at about 02:00 (extra panels) and 02:05 UTC (block); dispatch on all four venues at 02:06 UTC. Joined table: [QUOTE-JOIN-xarray11947-quote-01.md](../../../results/phase2/quotes/QUOTE-JOIN-xarray11947-quote-01.md). **Greptile reviews are pending:** review PRs 131–141 are open, but the Greptile account is out of review credits.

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

## Figure: $15.25 (approved)

The same split and Architect buyer caps as the earlier blocks: Architect $3.50 (premium cap 2.24; cheapest, balanced and economy 0.42 each), Auto Code $3.50, Jev Router $4.50, Pareto Code $3.75. OpenRouter credit left before this block: $15.50.

## Known confounds

- First xarray grader: tests that need optional packages not in the image are skipped, so they are not required.
- Chunked arrays are listed in the issue but not tested.
- arm64 grader, as before. Results are comparable within this task only.

## Result: 13 first attempts, 9 test solves

| Arm | Served | Settled | Tests | Greptile |
|---|---|---|---|---|
| Architect cheapest | solar-mini-4.5 | $0.000000 | 249/250 | pending |
| Architect economy | — | unknown | HTTP 524 after 125.2 s | — |
| Architect balanced | kimi-k3.1-pro (marscompute) | $0.023056 | 246/250 | pending |
| Architect premium | claude-fable-latest | $0.384817 | **250/250** | pending |
| Auto Code low | gemini-4-neon | $0.495516 | **250/250** | pending |
| Auto Code medium | gpt-6.2-sol | $0.033811 | **250/250** | pending |
| Auto Code high | gemini-4-hydrogen | $0.180371 | **250/250** | pending |
| Jev Router low | deepseek-v4.1-flash (Relace) | $0.006014 | empty response | — |
| Jev Router medium | gemini-4-hydrogen | $0.071013 | **250/250** | pending |
| Jev Router high | gemini-4-neon | $0.407571 | **250/250** | pending |
| Pareto Code low | claude-haiku-5.5 | $0.002418 | **250/250** | pending |
| Pareto Code medium | gpt-6.1-terra | $0.015161 | **250/250** | pending |
| Pareto Code high | claude-opus-5.5 | $0.075412 | **250/250** | pending |

Spend: OpenRouter $1.28728586, equal to the account usage rise over the block; Architect $0.40787331 plus one unknown charge (economy, at most $0.42 by its buyer cap).

### Observations

- **Auto Code's low tier was its most expensive arm.** It picked Gemini 4 Neon, which spent 30,731 reasoning tokens over 249 s for $0.4955: more than Auto Code high ($0.18, Gemini 4 Hydrogen) and fifteen times Auto Code medium ($0.034, GPT 6.2 Sol). All three solved.
- **The cheapest solve was Pareto Code low** (Claude Haiku 5.5, $0.0024).
- **Architect cheapest fixed datetimes but not timedeltas.** Its change converts the target with the coordinate's unit only for datetime64, so the fail-to-pass `test_timedelta_mismatched_units` still fails.
- **Architect balanced broke cftime coordinates.** Kimi K3.1 Pro calls `np.datetime_data` on every datetime-like coordinate, including cftime ones, whose dtype is object, so four pass-to-pass cftime tests (`test_3641`, `test_cftime`, `test_cftime_list_of_strings`, `test_cftime_single_string`) raise `TypeError`.
- **Jev Router low returned no content.** DeepSeek v4.1 Flash used all 16,046 completion tokens on reasoning (a draft diff is visible there) and finished with `stop` and an empty message, so there is no diff to grade.
- **Architect economy hit the ~125 s front-end timeout again.**
