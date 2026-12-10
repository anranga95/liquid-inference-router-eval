# pytest 15486 · quote-linked block, replicate 1

**Status: proposed 2026-12-10, not approved.** No paid request until the user names a figure.

## Why this task

The next task in the pre-registered draw ([selection.json](selection.json)). Position 5, pydata/xarray#11983, was rejected under check (b): one fail-to-pass case pins the exact return value of an internal helper the issue never mentions.

| | |
|---|---|
| Upstream | [pytest-dev/pytest#15486](https://github.com/pytest-dev/pytest/pull/15486), fixing [#15412](https://github.com/pytest-dev/pytest/issues/15412) (opened 2026-11-17), merged 2026-11-29 |
| Difficulty | Easy. `pytest.approx(..., rel=...)` raises for non-numeric expected values such as `None`; the upstream fix deletes the `SupportsAbs` check in `ApproxScalar.__init__` (`src/_pytest/approx.py`, +2/-7). The issue links both code locations |
| Base | `98b6887efeeb73a0b0e3703c4e313824183a7f8a` |
| Prompt | [prompt.txt](../../pytest/15486/prompt.txt), SHA-256 `c767804d…7ded`, 47,352 bytes (about 11,800 tokens): issue title and body, the fixed instruction, then the full `src/_pytest/approx.py`. Same format as the earlier blocks |
| Tests | 200 required, all of `testing/python/approx.py`: 13 fail-to-pass and 187 pass-to-pass. **Base 187/200, upstream fix 200/200**, identical across three runs each |
| Grader | [Dockerfile](../../pytest/15486/Dockerfile): the pytest 15439 recipe with the new base commit. Local image `cvi/pytest-15486:grader`, ID `sha256:fc1c786c…`, linux/arm64, Python 3.12.16, pytest `10.0.0.dev94+g98b6887ef`. Run with `--network none` by the same [grade_docker.sh](../../pytest/15486/grade_docker.sh). `tests_sha256` `3f8bca45…3993` |
| Review | Greptile on PRs against `baseline/pytest-15486` (`approx.py` at the base commit), body = problem statement only |

## Proposed figure: $15.25

The same split and Architect buyer caps as the earlier blocks: Architect $3.50 (premium cap 2.24; cheapest, balanced and economy 0.42 each), Auto Code $3.50, Jev Router $4.50, Pareto Code $3.75. OpenRouter credit left before this block: $16.94.

## Known confounds

- An earlier, closed PR for the same issue (#15413) was public from 2026-11-18, and the issue from 2026-11-17.
- The merged fix was written with Claude (branch `claude/project-thread-mg8z1l`).
- arm64 grader, as before. Results are comparable within this task only.
