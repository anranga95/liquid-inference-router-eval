# astropy 21004 · quote-linked block, replicate 1

**Status: proposed, not approved.** No paid request until the user names a figure.

## Why this task

Both pytest 15439 replicates were solved by 11 of 13 arms, so that task cannot separate the routers on correctness. This block takes the next task in the same pre-registered draw ([selection.json](selection.json)).

| | |
|---|---|
| Upstream | [astropy/astropy#21004](https://github.com/astropy/astropy/pull/21004), fixing [#20789](https://github.com/astropy/astropy/issues/20789) (opened 2026-11-05), merged 2026-12-04 |
| Difficulty | Medium. About 20 lines in two functions (`add_datasum`, `add_checksum` in `astropy/io/fits/hdu/base.py`). The fix has to tell a user's comment from the default timestamped one; the issue names the call path but not the rule |
| Base | `9a89cad2ebe0e0d7eb9657bb8aa4279fe6b15c5a` (first parent of the merge) |
| Prompt | [prompt.txt](../../astropy/21004/prompt.txt), SHA-256 `a3902d4b…a0cf3`, 61,362 bytes (about 15,000 tokens): issue title and body, the fixed instruction, then the full `astropy/io/fits/hdu/base.py`. Same format as pytest 15439 |
| Tests | 23 required from `astropy/io/fits/tests/test_checksum.py`: 1 fail-to-pass (`TestChecksumFunctions::test_preserve_comment`) and 22 pass-to-pass. **Base 22/23, upstream fix 23/23**, identical across three runs each |
| Grader | [Dockerfile](../../astropy/21004/Dockerfile) on the same pinned `python:3.12-slim` digest as pytest 15439, plus build-essential. Local image `cvi/astropy-21004:grader`, ID `sha256:549cd255…`, linux/arm64, astropy `9.0.0.dev63+g9a89cad2e`, numpy 2.5.5, pytest 9.2.0. Run with `--network none` by the same [grade_docker.sh](../../astropy/21004/grade_docker.sh). `tests_sha256` `a91bbaa5…db77` |
| Review | Greptile on PRs against `baseline/astropy-21004` (base.py at the base commit), body = problem statement only |

## Known confounds

- Only the touched test file is required, as for pytest 15439. A candidate that breaks other `io.fits` behaviour outside `test_checksum.py` is not caught by tests; Greptile may flag it.
- The edited pass-to-pass assertions require default timestamped comments to keep refreshing (see selection.json, check b).
- An earlier closed PR for the same issue (#20825) was public from 2026-11-11.
- arm64 grader, as for pytest 15439. Results are comparable within this task only.
