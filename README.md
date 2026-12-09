# OpenRouter arm — more-itertools #1308 crossover (December pilot)

This is a matched crossover with the LI run of #1308 (`results/december-pilot`, candidates 11–12). The LI ledger is unchanged; everything here lives on `openrouter/1308/*` branches.

## What was matched to LI
- **Upstream pin:** base `1ea82a711c69f590054987b5cb194157f8ce8ac4`. Test overlay `tests/test_more.py` comes from `67fcf640477c78605580f5ee703a54c73c1e7a8a` (sha256 `c7c87a4a…`, the same as LI's `test_sha`).
- **Prompt:** LI's frozen `manifests/more-itertools-1308-prompt.txt`, 3,982 bytes, sha256 `14fbc312e7f37b194efdffe699a8e9147b212d9e18d0f3fcf9c8c97e2e6bdd78`. It was sent the way LI sent it: one user message, with an 8,192 output-token limit.
- **Extraction:** `scripts/splice.py` takes the reply as received, uses the first fenced block if there is one, and replaces the base `class bucket` with it. Applied to LI's candidate-12 submission, this rule reproduces LI's graded `more.py` byte for byte.
- **Solve criterion:** `tests.test_more.BucketTests`, LI's criterion. The full `tests.test_more` suite was also run.
  - Base: `test_falsey_validator_is_honoured` fails. Upstream fix: 10/10 and 734/734.
  - Environment: Python 3.12 under `sandbox-exec` with `deny network*`. LI used a Python 3.10 Docker container.
- **Review:** same spec text and commit message as LI's PR #9. The baseline's `more_itertools/more.py` is the same file (identical git blob) as LI's `baseline/more-itertools-1308`.

## Request policy (same as the #1344 OpenRouter arm)
- `openrouter/auto` with plugin `auto-router`, `cost_tier` low and then medium, one request each, with a separate `session_id` per request and no retries.
- `provider.max_price`: prompt ≤ $2/M, completion ≤ $8.50/M, $0 per-request, image and audio fees. `perplexity/*` excluded.
- Worst case per request: 6,000 input tokens × $2/M + 8,192 output tokens × $8.50/M = $0.0816.
- The low-tier request billed 1,053 cache-write tokens. Cache-write rates were already part of the bound check.

## Results
| request | tier | served model / provider | gen ID | wall s | in / out / reasoning | finish | billed $ | BucketTests / full | Greptile |
|---|---|---|---|---|---|---|---|---|---|
| req-low (cand-1de2be) | low | amazon/ergo-1.0-20261201 / Amazon Bedrock | gen-1796844797-NZsf8Qoml9VAb9trM24u | 12.1 | 1,057 / 4,751 / 3,805 | stop | 0.01557325 | 10/10, 734/734 **solved** | [PR #19](https://github.com/anranga95/liquid-inference-router-eval/pull/19): 4/5, 1 P2 |
| req-medium (cand-d3ded0) | medium | moonshotai/kimi-k3.1-pro-20261023 / Wafer | gen-1796844827-XaPjqKWHz6w9jyjSGeH8 | 6.8 | 968 / 1,274 / 430 | stop | 0.010564304 | 10/10, 734/734 **solved** | [PR #20](https://github.com/anranga95/liquid-inference-router-eval/pull/20): 4/5, 1 P2 |

- **Spend:** $0.026137554 in total. Each response's cost matches its generation record, and the key's usage rose by exactly this amount.
- **Solves:** 2/2. Cost per solve is $0.0156 for low and $0.0106 for medium.
- **Reviews:** both reviews cover the candidate SHA. Both P2 findings ask for regression tests, which the prompt ruled out (it asked for the replacement class only). No correctness findings.
- **Router metadata:**
  - Low: 3 of 5 candidates resolved, `reason: initial`. ergo's estimate was $0.00243, and it billed 6.4× that.
  - Medium: one candidate, Kimi at effort `high`. Estimate $0.01588, billed 0.67× that.

## Matched 2×2 (same prompts, tests, base and 8,192-token limit; one request per cell)
| issue | LI economy | LI balanced | OpenRouter low | OpenRouter medium |
|---|---|---|---|---|
| #1344 | glm-5.3-flash, empty (length), $0.000699 | kimi-k3.1-pro, solved, $0.006336, 452 reasoning tokens, 5/5 | ergo-1.0 / Relace, empty (length), $0.022843 | kimi-k3.1-pro, solved, $0.026577, 2,963 reasoning tokens, 4/5 |
| #1308 | glm-5.3-flash, empty (length), $0.000690 | kimi-k3.1-pro, solved, $0.004068, 125 reasoning tokens, 5/5 | ergo-1.0 / Bedrock, solved, $0.015573, 3,805 reasoning tokens, 4/5 | kimi-k3.1-pro, solved, $0.010564, 430 reasoning tokens, 4/5 |

| platform | requests | solves | spend | $/solve |
|---|---|---|---|---|
| LI (economy + balanced) | 4 | 2 | $0.011793 | $0.00590 |
| OpenRouter (low + medium) | 4 | 3 | $0.075557 | $0.02519 |
| LI balanced only | 2 | 2 | $0.010404 | $0.00520 |
| OpenRouter medium only | 2 | 2 | $0.037141 | $0.01857 |

Reasoning traces and keys are excluded from `receipts/`.
