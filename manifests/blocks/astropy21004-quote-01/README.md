# astropy 21004 · quote-linked block, replicate 1

**Status: run 2026-12-10.** Approved $15.25 at 22:03 UTC. Captures at 22:05:19 (extra panels) and 22:10:18 UTC (block); dispatch on all four venues at 22:11:18 UTC. Joined table: [QUOTE-JOIN-astropy21004-quote-01.md](../../../results/phase2/quotes/QUOTE-JOIN-astropy21004-quote-01.md).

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

## Result: 13 first attempts, 0 test solves

| Arm | Served | Settled | Outcome | Greptile |
|---|---|---|---|---|
| Architect cheapest | solar-mini-4.5 | $0.000000 | no applicable diff | — |
| Architect economy | — | unknown | HTTP 524 after 125.2 s | — |
| Architect balanced | kimi-k3.1-pro (marscompute) | $0.073130 | 19/23 | 4/5 |
| Architect premium | — | unknown | HTTP 524 after 125.2 s | — |
| Auto Code low | gemini-4-hydrogen | $0.446465 | no applicable diff | — |
| Auto Code medium | gemini-4-hydrogen | $0.197397 | no applicable diff | — |
| Auto Code high | gemini-4-hydrogen | $0.246882 | 22/23 | 4/5 |
| Jev Router low | amazon/ergo-1.0 (Wafer) | $0.352701 | 21/23 | 5/5 |
| Jev Router medium | claude-sonnet-5.5 | $0.063143 | no applicable diff | — |
| Jev Router high | claude-sonnet-5.5 | $0.022569 | no applicable diff | — |
| Pareto Code low | claude-haiku-5.5 | $0.003760 | no applicable diff | — |
| Pareto Code medium | gpt-6.1-terra | $0.023811 | 21/23 | 4/5 |
| Pareto Code high | claude-opus-5.5 | $0.120572 | 22/23 | 4/5 |

Spend: OpenRouter $1.4772997, equal to the account usage rise over the block; Architect $0.07312956 plus two unknown charges (economy and premium, at most $0.42 and $2.24 by their buyer caps).

### How the applied patches failed

- **Lost on reopen** (Auto Code high, Pareto Code high): the custom comment is remembered on the HDU object for the session only, so the fail-to-pass test, which writes the file and reopens it, fails.
- **Preserve every comment** (Jev Router low, Pareto Code medium, Architect balanced): default timestamped comments are frozen too, so the edited pass-to-pass `test_open_update_mode_update_checksum` fails (this is the judgement call in [selection.json](selection.json), check b), along with `test_overwrite_invalid`. Architect balanced also breaks `test_variable_length_table_data2` and `3`.
- Diagnostic only, not recorded: with the two edited tests held at their pre-fix versions, the upstream fix itself fails the old `test_overwrite_invalid` (so that edit was required by the fix), and Jev Router low and Pareto Code medium fail only that same test. Under the original tests they would have matched the reference. Files: `OpenRouter/run-phase2-astropy21004/grades/21004alt/`.

### Patches that did not apply

All six fail the frozen rule (first fenced diff, `git apply --recount`) for reasons in the model output, not in extraction:

- Architect cheapest, Auto Code low and medium: every hunk's old text is in the base file, but the last hunk ends with no trailing context, so `git apply` requires it to match at the end of the file. GNU `patch` rejects them too (wrong hunk counts). Applied leniently (`git apply --recount --unidiff-zero`, diagnostic only) none solves: 18/23, 22/23, 22/23.
- Jev Router medium and high, Pareto Code low: hunk headers point at line 1 or are empty (`@@ -1,0 +1,0 @@`).

### Other observations

- **Architect's front end cuts requests at about 125 s.** Economy and premium both returned Cloudflare's plain-text `error code: 524` after 125.2 s; balanced finished in 101.4 s with 20,195 reasoning tokens. With non-streaming requests, any Architect answer that takes longer than about two minutes cannot be received.
- **Jev Router low served `amazon/ergo-1.0-20261201`,** a model released 2026-12-01, after the issue and the earlier PR #20825 and three days before the merge. It reasoned for 111,749 tokens over 17.9 minutes. It was not in either quote panel (catalog price only).
- **Jev Router high reused medium's prompt cache:** both served Sonnet 5.5 on Claude Platform on AWS 67 s apart; high was billed 20,514 cached input tokens, medium none.
