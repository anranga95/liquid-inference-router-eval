# pytest 15571 · quote-linked block, replicate 1

**Status: proposed 2026-12-10, not approved.** No paid request until the user names a figure.

## Why this task

astropy21004-quote-01 had no test solves in 13 arms: six malformed diffs, two Architect timeouts and five patches that applied, none of them correct. This block takes the next task in the same pre-registered draw ([selection.json](selection.json), position 4). It is a much smaller task: one condition in one function, a 7.7 KB prompt against 61 KB for astropy 21004.

| | |
|---|---|
| Upstream | [pytest-dev/pytest#15571](https://github.com/pytest-dev/pytest/pull/15571), fixing [#15570](https://github.com/pytest-dev/pytest/issues/15570) (opened 2026-12-09), merged 2026-12-09 |
| Difficulty | Easy. One `case` guard in `_compare_eq_any` (`src/_pytest/assertion/_compare_any.py`, +5/-2). The issue names the faulty condition |
| Base | `fbd7387aa9d5b49352e62a881d524e4624ce4db0` (first parent of the merge) |
| Prompt | [prompt.txt](../../pytest/15571/prompt.txt), SHA-256 `35dca937…e4ec`, 7,674 bytes (about 1,900 tokens): issue title and body, the fixed instruction, then the full `src/_pytest/assertion/_compare_any.py`. Same format as pytest 15439 and astropy 21004 |
| Tests | 213 required, all of `testing/test_assertion.py`: 1 fail-to-pass (`TestAssert_reprcompare_dataclass::test_comparing_dataclass_types`) and 212 pass-to-pass. **Base 212/213, upstream fix 213/213**, identical across three runs each |
| Grader | [Dockerfile](../../pytest/15571/Dockerfile): the pytest 15439 recipe with the new base commit. Local image `cvi/pytest-15571:grader`, ID `sha256:526ecff9…`, linux/arm64, Python 3.12.16, pytest `10.0.0.dev121+gfbd7387aa`, attrs 26.1.0. Run with `--network none` by the same [grade_docker.sh](../../pytest/15571/grade_docker.sh). `tests_sha256` `3fd7d917…f53a` |
| Review | Greptile on PRs against `baseline/pytest-15571` (`_compare_any.py` at the base commit), body = problem statement only |

## Proposed figure: $15.25

The same split and Architect buyer caps as astropy21004-quote-01, so the two blocks stay comparable: Architect $3.50 (premium cap 2.24; cheapest, balanced and economy 0.42 each), Auto Code $3.50, Jev Router $4.50, Pareto Code $3.75. Spend should be well under that, because the prompt is about an eighth the size. OpenRouter credit left before this block: $17.28.

## Known confounds

- For classes, the added test requires that no custom explanation is produced; the issue does not say what should replace the wrong one (selection.json, check b).
- The issue prose points at the faulty condition, so this mainly tests whether a router's pick can make a small, correct edit with a well-formed diff.
- The issue says it was written with Claude Code (Claude Opus 5.5).
- arm64 grader, as before. Results are comparable within this task only.
