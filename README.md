# OpenRouter arm — more-itertools #1344 (December pilot)

Separate from the Liquid Inference ledger (`results/december-pilot`, issue #1308). Branches: `openrouter/1344/{baseline,candidate/*,results}`.

## Setup
- Upstream `more-itertools/more-itertools` pinned at `08dca284ba5446a026afdc34067b658f9da989eb`. Grader-only reference fix: PR #1345 at `f42daddf205f335fea6e200dad46049f33e71221`.
- Held-out regression: `grader/test_issue1344_heldout.py` (the two upstream tests, `test_eq_above_maxsize` and `test_hash_above_maxsize`). On base: 2 tests, 9 subtest errors (`OverflowError`). On the upstream fix: 2/2 pass. Existing `tests/test_more.py` from base: 738/738 on both.
- Test command: `grader/grade.sh <tree>`. It runs Python 3.12 `unittest` under `sandbox-exec` with `deny network*`, with no installs.
- Prompt: `prompt/prompt.md`, 10,214 bytes, sha256 `7c73fa1b5dc996a69b65373221cd400de999b9455b949743e053dbeb7aef4c70`. It contains a behavior-only bug description, the complete base `numeric_range` class, and the output format. It omits the issue's fix hint, the upstream patch and all tests. Both tiers received the same bytes.
- Patch rule: take the first ```` ```diff ```` block in `choices[0].message.content` as received and apply it with `git apply --recount -p1` to a clean base. No repair.

## Request policy
- `POST /api/v1/chat/completions`, `model: openrouter/auto`, plugin `{"id":"auto-router","cost_tier":<tier>,"excluded_models":["perplexity/*"]}`, `max_tokens: 8192`.
- Each request had its own `session_id`, so the router could not treat the second request as the same session as the first (identical prompts would otherwise share a message fingerprint).
- One request per tier, sent sequentially (low, then medium). No retries.
- Live schema check, done at $0 before spending: the `cost_tier` enum is `low|medium|high|xhigh|max`. A bogus tier returns 400; low and medium pass validation. Unknown plugin fields are accepted silently, so field names were taken from the live OpenAPI spec (`preflight/schema_probes.json`).
- **Dollar bound.** The key limit ($250) does not enforce $0.10 per request or $0.20 total, and a relative cost tier sets no dollar ceiling. The bound comes from `provider.max_price` = prompt ≤ $2.00/M, completion ≤ $8.50/M, and $0 for per-request, image and audio fees.
  - Worst case per request: 12,000 input tokens × $2/M + 8,192 output tokens × $8.50/M = $0.0936. Two requests: ≤ $0.187.
  - Assumptions: the input is ≤ 12,000 tokens, because the prompt is 10,214 bytes and a tokenizer produces at most one token per byte, plus a template margin. Reasoning tokens count toward `max_tokens`; OpenRouter documents this only for "most providers". In-box catalog models were checked for cache-write and internal-reasoning rates. `perplexity/*` was excluded because it bills per search.
  - Client stop rule: if request 1 billed more than $0.10, request 2 would not be sent.
- **How the cap changes the experiment.** 112 of 466 priced catalog models are listed above the price limits (`preflight/budget_restriction.json`). This removes every model with output pricing above $8.50/M, including the $2/$10 tier (Claude Sonnet 5.x, GPT-6 sol) and all frontier models. At 8,192 output tokens, no model priced above $12.21/M output could fit under $0.10 in any case. The results therefore describe auto-routing within a sub-$8.50/M-output pool, not unconstrained auto-routing.

## Results
| request | tier | served model / provider | gen ID | wall s | in / out / reasoning tok | finish | billed $ | outcome | review |
|---|---|---|---|---|---|---|---|---|---|
| req-low | low | amazon/ergo-1.0-20261201 / Relace | gen-1796843232-xPdtHygn5ptfJZcqRYun | 180.2 | 2,954 / 8,192 / 8,192 | length | 0.0228432 | no patch (empty content) | none (no patch) |
| req-medium (cand-4f3bce) | medium | moonshotai/kimi-k3.1-pro-20261023 / Wafer | gen-1796843438-Ezgo7TUgs263QrXUNM7u | 26.9 | 2,659 / 3,198 / 2,963 | stop | 0.026576527 | **solved**: held-out 2/2, existing 738/738 | [PR #12](https://github.com/anranga95/liquid-inference-router-eval/pull/12): confidence 4/5, 1 P2 |

- Total settled spend: **$0.049419727**. Each request's response `usage.cost` equals its generation record `total_cost`, and the key's usage went from $0 to $0.049419727.
- Solves: low 0/1, so cost per solve is undefined. Medium 1/1 at $0.0266 per solve. Pooled: 1 solve at $0.0494 per solve.
- Greptile reviewed `acf4c3d`, which equals the candidate SHA. Its one finding (P2, [missing large-range regression tests](https://github.com/anranga95/liquid-inference-router-eval/pull/12#discussion_r4862186161)) is not a correctness defect, because the prompt told candidates not to add tests. The PR is closed and the branch kept.
- Repair proposals are in `results/repair-queue.json`, linked to their parent request IDs and not run.

## What the receipts show, and what is inference
- **Supplied by OpenRouter.** Each response carries a `jev-router` metadata stage that echoes the requested `cost_tier`, so both tiers were accepted. The stage also lists the candidates with estimated costs and `reason: "initial"`. OpenRouter gave no other routing explanation.
  - Low resolved 3 of 5 candidates, served ergo-1.0 with effort `null`, and estimated $0.0039. It billed $0.0228, 5.8× the estimate.
  - Medium resolved a single candidate, kimi-k3.1-pro at effort `high`, and estimated $0.0176. It billed $0.0266, 1.5× the estimate. Kimi was also the most expensive candidate on the low tier's list.
- **Inference, not established.**
  - Whether low-tier routing picks reasoning-heavy models that exhaust 8,192 tokens in general. This is n=1.
  - Whether the tiers differ in quality beyond this one task.
  - Whether the medium patch reflects memorization. The patch changes exactly the same lines as the upstream fix. The upstream issue and fix date from 2026-10-31 and 2026-11-04, after the served model's dated release of 2026-10-23, which makes training contamination unlikely but not ruled out.
  - The price cap may have changed which models the router chose.
- Unknown: reasoning effort for the low-tier model, and any routing reason beyond `initial`.

Reasoning traces and keys are excluded from `receipts/`.
