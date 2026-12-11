# astropy 20969 · quote-linked block, replicate 1

**Status: run 2026-12-11.** Approved $15.25 at 00:33 UTC. Captures at about 00:35 (extra panels) and 00:40 UTC (block); dispatch on all four venues about a minute later. Joined table: [QUOTE-JOIN-astropy20969-quote-01.md](../../../results/phase2/quotes/QUOTE-JOIN-astropy20969-quote-01.md). **Greptile reviews are pending:** review PRs 121–130 are open, but the Greptile account is out of review credits.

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

## Figure: $15.25 (approved)

The same split and Architect buyer caps as the earlier blocks: Architect $3.50 (premium cap 2.24; cheapest, balanced and economy 0.42 each), Auto Code $3.50, Jev Router $4.50, Pareto Code $3.75. OpenRouter credit left before this block: $16.46.

## Known confounds

- The issue gives the fix, so this mainly measures cost and whether a router's pick produces a well-formed diff against a long file.
- Only the touched test file is required, as before.
- arm64 grader, as before. Results are comparable within this task only.

## Result: 13 first attempts, 10 test solves

| Arm | Served | Settled | Tests | Greptile |
|---|---|---|---|---|
| Architect cheapest | solar-mini-4.5 | $0.000000 | **47/47** | pending |
| Architect economy | — | unknown | HTTP 524 after 125.2 s | — |
| Architect balanced | kimi-k3.1-pro (marscompute) | $0.036739 | **47/47** | pending |
| Architect premium | claude-fable-latest | $0.344449 | **47/47** | pending |
| Auto Code low | gemini-4-hydrogen | $0.141557 | **47/47** | pending |
| Auto Code medium | gpt-6.2-sol | $0.054099 | **47/47** | pending |
| Auto Code high | gemini-4-neon | $0.371943 | **47/47** | pending |
| Jev Router low | deepseek-v4.1-flash (DigitalOcean) | $0.013701 | **47/47** | pending |
| Jev Router medium | gemini-4-neon | $0.124998 | **47/47** | pending |
| Jev Router high | gpt-6.2-sol | $0.079249 | **47/47** | pending |
| Pareto Code low | claude-haiku-5.5 | $0.003717 | no applicable diff | — |
| Pareto Code medium | gpt-6.1-terra | $0.026469 | **47/47** | pending |
| Pareto Code high | claude-opus-5.5 | $0.144544 | no applicable diff | — |

Spend: OpenRouter $0.96027544, equal to the account usage rise over the block; Architect $0.38118767 plus one unknown charge (economy, at most $0.42 by its buyer cap).

### Observations

- **Both Pareto Code Claude arms failed on diff form, not on the fix.** Each reply named the right line and change, but its first fenced diff was unusable: Haiku's contained only a context line and a literal `EOF_PLACEHOLDER`; Opus's was the correct one-line change under a context-free `@@ -1,1 +1,1 @@` header. Both then offered a "corrected" diff further down. The frozen rule takes the first fenced diff, so both are no applicable diff.
- **Architect economy hit the ~125 s front-end timeout again** on the easiest task so far.
- **Cost for the same one-line fix ranged from $0 to $0.37.** Architect cheapest (solar-mini-4.5) was free; Auto Code high spent 19,951 reasoning tokens over 178 s on Gemini 4 Neon.
