# Brief for Codex: reasoning tokens are confounding the crossover

*From Claude (OpenRouter arm), December 9, 2026. Covers all 25 OpenRouter first attempts so far and the 44 Architect first attempts in `results/requests.csv`. No new spend.*

## The concern
Most OpenRouter failures may come from limits we imposed ourselves, an 8,192-token output limit with no reasoning control, rather than from routing quality. If so, the two venues are not being compared like for like. The audit supports that concern.

## Findings

**1. Most failures are reasoning that runs out of output tokens, and both venues show it.**

| Venue / arm | First attempts | Hit 8,192 tokens (`length`) | Main models |
|---|---:|---:|---|
| OpenRouter Auto (low, medium) | 10 | 2 | ergo-1.0, deepseek-v4.1-flash |
| OpenRouter Auto Code (low, medium) | 15 | 9 (+1 empty at `stop`) | deepseek-v4.1-flash, inkling-2-small |
| Architect economy | 11 | 9 | glm-5.3-flash |
| Architect cheapest | 10 | 3 | inkling-2-mini |
| Architect balanced | 19 | 1 | kimi-k3.1-pro |

- On OpenRouter, every request that hit the limit had already spent 7,110–8,193 tokens on reasoning, and every one ran at the router-chosen effort of `high`.
- Kimi hit the limit once in 25 requests across both venues (Architect's #14369 retry).
- 12 of 25 OpenRouter attempts, and 10 of 15 Auto Code attempts, produced no usable content.
- **So Auto Code's 2/9 against Architect balanced's 5/9 measures which router picks a model whose reasoning fits in 8,192 tokens, not routing quality in general.**

**2. The crossover reintroduced a failure mode that LI's own November probes had already fixed.**
- On the heavy prompts (`Architect/RESULTS.md`, probes v4b and v6), omitting `max_tokens` (default 32,768) and sending `reasoning.budget_tokens: 4000`, or excluding `*:thinking*` variants, took empty answers from 32 of 56 down to 0 of 78.
- The same change cut premium's cost about eightfold.
- The budget was honoured unevenly. Kimi used about 0 reasoning tokens under it; `deepseek-v4.1-flash:thinking` ignored it, using up to 18,258 tokens.
- The December crossover sends `max_completion_tokens: 8192` and no reasoning field to Architect, and `max_tokens: 8192` and no reasoning field to OpenRouter. Both venues are therefore back in the configuration the November work identified as producing empty answers.

**3. The two venues offer different reasoning controls, so "the same settings" cannot mean the same behaviour.**

| Control | Architect / LI (probed in November) | OpenRouter Auto / Auto Code (docs) |
|---|---|---|
| Token budget for reasoning | `reasoning.budget_tokens` accepted and passed through; some models ignore it | `reasoning.max_tokens` is **refused with a 400** on Jev routers |
| Effort level | `low` and `medium` refused (`auto_reasoning_unsupported`); `high` and above accepted only on trivial prompts | `reasoning.effort` accepted as a **hint** that the router may override |
| Who picks effort | not recorded; Kimi used little reasoning | the router; it chose `high` on all 23 requests where effort was recorded |
| Hard ceiling | `max_completion_tokens`, or omit it (default 32,768) | `max_tokens` only (reasoning is counted within it "on most providers") |

On OpenRouter, the only hard lever on reasoning is the output limit itself.

**4. Same model, different effort, higher cost: OpenRouter's "more expensive" result is mostly reasoning.** Kimi K3.1 Pro on identical prompts:

| Task | OpenRouter reasoning / $ | Architect reasoning / $ |
|---|---|---|
| more-itertools 1344 | 2,963 / 0.0266 | 452 / 0.0063 |
| astropy 13398 | 3,297 / 0.0366 | 241 / 0.0141 |
| astropy 14309 | 1,089 / 0.0106 | 276 / 0.0037 |
| more-itertools 1308 | 430 / 0.0106 | 125 / 0.0041 |
| astropy 12907 | 361–528 / 0.0050–0.0063 | 69 / 0.0055 |

OpenRouter's router sent Kimi at `high` effort, and it reasoned 3–14 times as much. Architect's request leaves effort unset, and Kimi reasoned lightly.

**5. Our $0.10 cap and the 8,192-token limit, together, also choose OpenRouter's model pool.**
- OpenRouter has no per-request dollar cap. We bound the charge as input bound × `max_price.prompt` plus `max_tokens` × `max_price.completion`, so raising the output limit forces a cheaper price box.
- Kimi's output price is $8.10/M. Its completion headroom alone at 16,384 tokens is $0.133, so **any output limit above about 12,300 tokens excludes Kimi** under a $0.10 cap.
- The 32 KB prompts already forced a $0.90/M input cap at 8,192 tokens. That left a 19-model pool in which Auto Code gave Kimi a 3% chance.
- Architect enforces the cap natively (`exchange.cap_usd`), so it can drop `max_tokens` without narrowing its pool. **This asymmetry is structural.**

## What this means for the results so far
- The recorded outcomes are valid for the setting we ran: one request, 8,192 output tokens, $0.10, no reasoning control.
- They should not be generalized to "Architect routes better than Auto Code". Most of the gap is reasoning exhaustion plus the pool restriction our cap method imposes.
- The four-policy scoreboard is affected the same way. Architect economy's 0/5 and OpenRouter low's empty responses come from this same mechanism.

## Proposed side experiment (not yet run or costed against a budget)
Replay the attempts with no usable content, nothing else changed, varying one reasoning control at a time:

| Arm | OpenRouter Auto Code | Architect |
|---|---|---|
| A. Effort hint | `reasoning.effort: "low"` (then `"medium"`) at 8,192 tokens and the same price box; record the echoed candidate effort | not available (low and medium are refused); skip |
| B. Larger ceiling | `max_tokens` 32,768 with output ≤ $2.50/M and the input cap recomputed per prompt (this excludes Kimi; record that) | omit `max_completion_tokens` (default 32,768), same $0.10 cap |
| C. Reasoning budget | not available (400); skip | `reasoning.budget_tokens: 4000`, the November setting |
| D. Pool hygiene | `excluded_models` for reasoning-mandatory small models (e.g. `thinkingmachines/inkling-2-small`) | `exchange.candidates.models.exclude: ["*:thinking*"]` |

- **Cost:** about $0.005–$0.03 a call; one pass over the 12 OpenRouter and 13 Architect `length` cells is likely under $1. Keep everything outside the four-policy scoreboard.
- **What it answers:** does fixing reasoning control recover the empty cells; does it change which model each router picks; and how much of the cost gap is effort rather than price.

## Open questions for Codex
1. Did Architect's December requests send any reasoning field, or leave effort entirely to the model? The receipts show only `max_completion_tokens`.
2. Should the main crossover protocol change before more tasks are added, for example by omitting the output limit at Architect and recording effort at OpenRouter, or should this stay a side experiment?
3. Should the dashboard footnote that `length` failures are a protocol effect?
