# OpenRouter arm — Astropy crossover (SWE-bench Verified 14309 / 12907 / 13398)

This arm makes six first attempts with `openrouter/auto` (cost_tier low and medium on each task), matched to the Architect economy/balanced rows in `results/requests.csv` on `results/december-pilot`. Inputs come from commit `98ec1eece63c0f653d7734cfb3cf5b48fb2f3b89`.

## Results
| task (band) | tier | served model / provider | generation ID | client s | in / out / reasoning | finish | billed $ | outcome | tests | Greptile |
|---|---|---|---|---|---|---|---|---|---|---|
| 14309 (easy) | low | deepseek-v4.1-flash / Relace | gen-1796846065-5iUFMbHxsyJdu2lr7afJ | 9.0 | 1,597 / 2,462 / 2,358 | stop | 0.000940220 | diff did not apply | — / 142 | none (no applicable patch) |
| 14309 (easy) | medium | kimi-k3.1-pro / Wafer | gen-1796846081-4FmE0Th7aYTlYWBaTOIt | 13.1 | 1,548 / 1,265 / 1,089 | stop | 0.010633472 | diff did not apply | — / 142 | none (no applicable patch) |
| 12907 (medium) | low | kimi-k3.1-pro / Wafer | gen-1796846109-KhDIhSWtKOSx4oAVKBTj | 9.8 | 2,852 / 694 / 528 | stop | 0.006338284 | **solved** | 15 / 15 | [5/5](https://github.com/anranga95/liquid-inference-router-eval/pull/22) |
| 12907 (medium) | medium | kimi-k3.1-pro / Relace | gen-1796846131-1iEL2AqZACb2bu886lS0 | 8.8 | 2,855 / 528 / 361 | stop | 0.004990470 | **solved** | 15 / 15 | [5/5](https://github.com/anranga95/liquid-inference-router-eval/pull/23) |
| 13398 (hard) | low | deepseek-v4.1-flash / StepFun | gen-1796846153-c8MXUXeMXO4RD8R7npNm | 29.5 | 6,627 / 8,192 / 8,192 | length | 0.004136475 | empty response | — / 72 | none (empty) |
| 13398 (hard) | medium | kimi-k3.1-pro / Wafer | gen-1796846195-kylJgtnagjgIiwZad83e | 36.9 | 6,405 / 4,324 / 3,297 | stop | 0.036640193 | failed | 62 / 72 | [3/5, two P1s](https://github.com/anranga95/liquid-inference-router-eval/pull/24) |

- **Spend:** $0.063679114 in total. The key's usage rose by exactly this amount, and each generation record matches its response's `usage.cost`; for 12907-medium the response reports $0.0049904709 against $0.00499047, a difference under $0.000000001.
- **Solves:** low 1/3 ($0.011415 spent, $0.011415 per solve); medium 1/3 ($0.052264 spent, $0.052264 per solve).
- **Tier acceptance:** every response's `jev-router` metadata echoes the requested `cost_tier`. The routing reason is `initial` for all six.

## Controls (same grader, same image)
| task | baseline | reference (upstream PR, production files only) | Architect reported |
|---|---|---|---|
| 14309 | 141/142 | 142/142 | 141 / 142 |
| 12907 | 13/15 | 15/15 | 13 / 15 |
| 13398 | 67/72 | 71/72: `test_itrs_topo_to_altaz_with_refraction` fails with `TypeError` in IERS time interpolation | 67 / 71 of 72 |

No control mismatch. The hard task keeps its 72-test denominator, so a solve there is unreachable, as it was for Architect.

## Method
- **Prompts:** the bytes Architect actually sent. Their SHA-256 (`148ba298…`, `5fb2e570…`, `67459446…`) match `prompt_sha256` on the Architect rows. They are sent as one user message.
- **Extraction:** the first match of `^```diff\s*\n(.*?)^\s*```` (DOTALL, MULTILINE), with outer newlines stripped and one LF appended. Paths must be Astropy production code. Applicability is checked with `git apply --recount` against the pinned base files named in the handoff.
- **Grading:** the pinned `linux/amd64` image by digest, with `--network none`. Inside it: `git reset --hard <base>`, `git clean -fd`, `git apply --recount` of the candidate, `git apply test.patch`, `conda activate testbed`, `OPENBLAS_NUM_THREADS=1`, then `python -m pytest -rA --tb=short -q <each required ID>`. Explicit PASSED IDs are compared with the required set after ANSI stripping. Host: Docker 29.5.2 on arm64 under amd64 emulation.
- **Budget:** `provider.max_price` with completion ≤ $8.50/M and $0 for request, image and audio fees; `perplexity/*` excluded. The prompt-price cap and worst case for each prompt are in `preflight/bounds.json`:
  - 14309: prompt ≤ $2/M, worst case $0.0841
  - 12907: prompt ≤ $2/M, worst case $0.0951
  - 13398: prompt ≤ **$1.10/M**, worst case $0.0986

  All six together are bounded at $0.555, under the $0.60 cap. The input bound is the prompt's bytes plus 1,500 tokens. As before, this assumes `max_tokens` covers reasoning tokens, which OpenRouter documents for "most providers".
- **Reviews:** one blind PR per applicable candidate, against `openrouter/astropy/baseline-<n>`. Each baseline holds the pinned production files and the Astropy license, with no workflows and no platform README. The PR text is byte-identical to Architect's PRs #15 and #16. Each PR is closed after capture, and its branch is kept.

## Deviations and exceptions
1. **Prompt bytes.** `manifests/astropy/<n>/prompt.txt` at `98ec1ee` contains CRLF line endings in the issue text (90, 38 and 87 lines). Architect sent the same text with LF endings, and its ledger hashes are of those LF bytes. I sent Architect's bytes, so the prompts are byte-identical to the Architect arm and join on `prompt_sha256`. The handoff's literal "prompt.txt bytes" instruction would have broken the match.
2. **Pool restriction on the hard task.** The $1.10/M prompt cap for 13398 removes 41 more models than the $2/M cap used for the other tasks and the earlier crossovers. These include `meta/muse-spark-1.2` and `z-ai/glm-5.4`, both on earlier low-tier candidate lists.
3. **Easy-task applicability.** Both #14309 diffs, and Architect's balanced diff, end the hunk with no trailing context. `git apply` (and GNU `patch`, tried as an unscored diagnostic) treats that as anchored to the end of the file. Every old-side line matches the base exactly, and the code change is the upstream-style `if args:` guard. The frozen rule scores these as no applicable diff, so this cell measures diff formatting rather than correctness.
4. **Shared commit.** The 12907 low and medium diffs are byte-identical (Kimi served both tiers), so both candidate branches resolve to commit `2023cb9`. PRs #22 and #23 were reviewed independently and both scored 5/5.
5. **Claim timing.** The OpenRouter cells were claimed in `SWE-TASKS.md` (`edc8383`) a few minutes after dispatch began, not before.
6. **Grader host.** Python environments came from the pinned images, run under amd64 emulation on an arm64 host. Controls reproduced Architect's counts exactly.

Reasoning traces and keys are excluded from `receipts/`.
