# OpenRouter Auto Code medium: Astropy round three (7336 / 14365 / 14369)

This batch is three first attempts on `openrouter/auto-code` with `cost_tier: "medium"`, which Auto Code runs as its default policy. Inputs come from commit `89634811ec70d1e5149a61dafcdb1d9673a2c3a2`. It is a two-policy batch: these tasks are excluded from the four-policy scoreboard.

## Results
| Task (band) | Request | Served model / provider | Generation ID | Client time | Input / output / reasoning tokens | Finish | Billed $ | Outcome | Tests | Greptile |
|---|---|---|---|---|---|---|---|---|---|---|
| 7336 (easy) | 7336-medium | inkling-2-small-20261107 / PrimeIntellect | gen-1796848487-bG2Vk9JuPVCp3lrMnkCm | 39.6 s | 2,754 / 7,102 / 6,616 | stop | 0.0039641 | **solved** | 340 / 340 | [5/5](https://github.com/anranga95/liquid-inference-router-eval/pull/32) |
| 14365 (medium) | 14365-medium | deepseek-v4.1-flash-20261017 / Wafer | gen-1796848537-u8UPHaEy6bnafJOKtZKw | 18.0 s | 5,810 / 2,799 / 2,638 | stop | 0.00178296 | failed | 8 / 9 | [5/5](https://github.com/anranga95/liquid-inference-router-eval/pull/33) |
| 14369 (hard) | 14369-medium | deepseek-v4.1-flash-20261017 / Wafer | gen-1796848565-T31uQXteUCvjTqqYw6Eh | 38.3 s | 5,580 / 8,192 / 8,192 | length | 0.00429688 | empty response | — / 738 | none (empty) |

- **Spend:** $0.01004394 in total. The key's usage rose by exactly this amount once its meter caught up, and each generation record matches its response's `usage.cost`.
- **#14365:** the diff makes the `READ SERR/TERR` command regex case-insensitive. It still fails `test_roundtrip[True]`, the same test that fails on the base code. Greptile approved it anyway.
- **Routing:** each response's `jev-router` stage echoes `cost_tier: auto-code` under policy `jev-code-edit-weights-20261208`, with a 19-model pool. The resolved candidates were the same three each time, all at `high` effort:

  | Candidate | Selection probability |
  |---|---|
  | inkling-2-small or deepseek-v4.1-flash (whichever ranked first) | 0.50 |
  | the other of those two | 0.47 |
  | kimi-k3.1-pro | 0.03 |

## Controls (same grader, same image)
| Task | Baseline | Reference (production files from the upstream PR) |
|---|---|---|
| 7336 | 339/340 | 340/340 |
| 14365 | 8/9 | 9/9 |
| 14369 | 735/738 | 738/738 |

## Method
- **Prompts:** `prompt.txt` sent byte-for-byte as one user message. Before dispatch, the script asserted that each message's UTF-8 SHA-256 matches the Architect balanced `prompt_sha256`. Base and test hashes match too.
- **Budget:** `provider.max_price` with prompt ≤ $0.90/M and completion ≤ $8.50/M; request, image and audio fees at $0; `perplexity/*` excluded. This is the same cap as round two. The worst cases are $0.0803, $0.0905 and $0.0883 ($0.259 in total). The input bound is the prompt's bytes plus 1,500 tokens. Reasoning is assumed to count within `max_tokens`, which OpenRouter documents for "most providers".
- **Extraction, application and grading:** the same procedure as earlier rounds. Applicability is checked with `git apply --recount` against the pinned base's `astropy/` tree. Grading uses the pinned `linux/amd64` image with `--network none`. Inside it, the base is reset, the candidate applied with `git apply --recount`, then `test.patch`, and `python -m pytest -rA --tb=short -q <ids>` is run. Passed IDs are compared with the required IDs.
- **Reviews:** one blind PR per applicable candidate, against `openrouter/astropy-round3/baseline-<n>`. Each baseline holds the pinned production files, byte-identical to Architect's review baselines. The PR text is identical to Architect's PRs #29 and #30. Each PR is closed after capture, and its branch is kept.

## Deviations
1. **Router.** The handoff file names `openrouter/auto` medium. The operator chose `openrouter/auto-code` medium, which is what ran.
2. **Extra pytest flag on #7336.** That image ships pytest 3.3.1, where `-rA` prints no per-test PASSED lines, and `-q -v` cancel out. Its grading command therefore adds `-vv` (see `scripts/7336-pytest-extra.txt`). This only changes the output format; the same tests run, and the per-test counts match pytest's own totals (339 passed / 1 failed on the base code, 340 passed with the reference fix).
3. **Price cap.** The $0.90/M prompt cap narrows the pool Auto Code would otherwise route to, as in round two.
