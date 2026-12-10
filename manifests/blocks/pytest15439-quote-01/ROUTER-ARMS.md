# pytest 15439 · three more routers on the quote-linked block

**Status: run on 2026-12-10 at 20:01 UTC.** Nine OpenRouter-side arms (Auto Code, Jev Router, Pareto Code) were dispatched, graded, reviewed and recorded for $1.806; see [the joined table](../../../results/phase2/quotes/QUOTE-JOIN-pytest15439-quote-01.md). Cloudflare Auto was not run because the gateway was never set up. The plan below is kept as written before the run.

**Before the run: approved, not dispatched.** The user approved $9.50 on 2026-12-10 at 19:05 UTC ($4.50 Jev Router, $3.75 Pareto Code, $1.25 Cloudflare Auto). `openrouter/auto` was offered as a separate line and not approved. This adds arms to [the block plan](README.md); it does not change the seven arms already approved there. Machine-readable copy: [router-arms.json](router-arms.json).

Identifiers below were re-read from the vendors' live docs and the public OpenRouter catalog on 2026-12-10 (18:50 UTC). The two OpenRouter-hosted routers were then checked with one tiny request each; Cloudflare has not been exercised.

## What this adds

Seven new arms on the same task, prompt (`9ec3633d…c3e2`) and frozen tests, one request per arm, no retries.

| Router | Arms | Setting sent | Chooses effort? | Router fee |
|---|---|---|---|---|
| TypeSafe Jev Router (`typesafe/jev-router`) | 3 | plugin `jev-router`, `cost_tier` low, medium, high | Yes | None documented |
| OpenRouter Pareto Code (`openrouter/pareto-code`) | 3 | plugin `pareto-router`, `min_coding_score` 0.2, 0.5, 0.8 | Not documented | None ("adds no fee") |
| Cloudflare AI Gateway Auto (`cloudflare/auto`) | 1 | None exists | Not documented | None documented |

Routers inside coding products (Cursor, GitHub Copilot) are out of scope. `openrouter/auto`, the general router, is not in this plan; adding it needs its own approval and budget line.

- **Jev Router** is the decision model behind Auto Code, which the docs describe as a coding policy on the same engine. Jev Router against Auto Code holds the classifier fixed and varies the policy. They are not independent routers.
- **Pareto Code** uses no classifier. It takes the cheapest model in a tier of a shortlist ranked by Artificial Analysis's FrontierCode-AA 2.0 score.
- **Cloudflare Auto** is a separate classifier from another vendor, with its own cross-lab pool and no tiers.

## What the docs confirm, and what they changed

| Item | Draft | Live docs |
|---|---|---|
| Slugs `typesafe/jev-router`, `openrouter/pareto-code` | as written | Both in the public catalog |
| Plugin ids `jev-router`, `pareto-router` | as written | Confirmed. `decisions-router` is an alias of `jev-router`. Unknown plugin fields return 400 |
| Pareto tiers | 0.2 / 0.5 / 0.8 = low / medium / high | Confirmed: below 0.33 low, 0.33 to below 0.66 medium, 0.66 and up high. Omitted means high |
| Pareto stickiness | per session or first-message fingerprint, 5 minutes | Confirmed. The kept model is reused only while it is in the requested tier's shortlist, and tiers are nested (low is the whole shortlist) |
| Cloudflare endpoint and auth | `/compat/chat/completions`, `cf-aig-authorization` | Confirmed. The docs call this endpoint deprecated for single-model use but use it for Auto Router |
| Cloudflare routing headers | `cf-aig-routed-model`, `cf-aig-routing-reason` | Confirmed, plus `cf-aig-routing-decision-id`, `cf-aig-request-id` and `cf-aig-log-id` |
| Cloudflare default pool | six extra candidates | Eight models: Claude Haiku 5.5, Opus 5.5, Sonnet 5.5, DeepSeek v4.1 Flash 1017 (Workers AI), Gemini 4 Neon, GPT-6 Luna, GPT-6.2 Sol, Grok 4.7 |
| Cloudflare token | AI Gateway Run | **Run and Read.** The log entry that holds the cost is read from the logs API, which needs AI Gateway Read |
| Cloudflare router fee | "free in beta" | The Auto Router page states no fee and no beta. Recorded as "none documented" |
| Second quote capture | "at the same time" | **Not possible.** The collector spaces captures five minutes apart across all experiment IDs, with no override |

## Identifier checks (2026-12-10, 19:06 UTC)

One request per router: "Reply with ok", 64-token limit, lowest setting, its own session. These are not experimental arms. Their bills count toward each router's cap.

| Router | Result | Served | Setting echoed in metadata | Bill |
|---|---|---|---|---|
| Jev Router | HTTP 200 | `meta/muse-spark-1.2-20260805` (Meta) | `jev-router` stage, `cost_tier: "low"` | $0.00014125 |
| Pareto Code | HTTP 200 | `anthropic/claude-haiku-5.5-20261007` | `pareto-router` stage, `tier_requested: "low"`, `tier_actual: "low"` | $0.0000034 |
| Cloudflare Auto | not run | | | gateway not set up |

Two things the docs did not say. Pareto's metadata does echo the tier, in a `pareto-router` stage with `tier_requested`, `tier_actual`, `resolved_to` and `fallback_models`, so a Pareto tier can be confirmed and a step into a neighbouring tier would show. Jev Router echoes the tier literally (`low`), where Auto Code echoes `auto-code-low`. Jev Router reported policy version `jev-code-edit-weights-20261208`, the same string Auto Code reported in the previous block.

## Request bodies

Chat completions, the frozen prompt as one user message, non-streaming. No output limit, reasoning hint, price or provider filter.

```
POST https://openrouter.ai/api/v1/chat/completions      header  X-OpenRouter-Metadata: enabled
{"model": "typesafe/jev-router", "messages": [...], "session_id": "<fresh per arm>",
 "plugins": [{"id": "jev-router", "cost_tier": "low" | "medium" | "high"}]}

{"model": "openrouter/pareto-code", "messages": [...], "session_id": "<fresh per arm>",
 "plugins": [{"id": "pareto-router", "min_coding_score": 0.2 | 0.5 | 0.8}]}

POST https://gateway.ai.cloudflare.com/v1/<account>/<gateway>/compat/chat/completions
header  cf-aig-authorization: Bearer <token>      header  cf-aig-skip-cache: true
{"model": "cloudflare/auto", "messages": [...]}
```

`scripts/openrouter_block.py dispatch --router <auto-code | jev-router | pareto-code | cloudflare-auto>` builds these from one table of router definitions. `--dry-run` prints the plan and reads the balance without sending anything.

## What gets recorded per arm

| Field | Jev Router and Pareto Code | Cloudflare Auto |
|---|---|---|
| Router | `venue`, `requested_endpoint` and `router_setting_value` on the record | the same, with no setting |
| Served model | generation record, else response `model` | `cf-aig-routed-model` header |
| Why it was chosen | Jev: `candidates`, `reason`, effort and the echoed `cost_tier` in the `jev-router` metadata stage. Pareto: `strategy: "pareto"` and the `pareto-router` stage's `tier_actual` and `fallback_models` | `cf-aig-routing-reason` header |
| Tokens | generation record | response `usage`, checked against the gateway log |
| Bill | OpenRouter generation record `total_cost` | gateway log `cost`. Cloudflare calls it an estimate, so the record says so and list price times tokens is shown beside it |

A bill that cannot be read stays unknown. It is never entered as zero, and any ratio that includes it is reported as unresolved.

## Controls

- **Fresh `session_id` per arm** on OpenRouter. Cloudflare gets no session ID, so its router decides per request.
- **Pareto runs low, then medium, then high.** A model kept from the low arm can be reused higher up only if it is in that tier, where it would also be the cheapest. Running downward could carry a high-tier pick into a tier it would not have won.
- **Jev Router order is randomised** before any request, like Auto Code.
- **Routers run side by side, arms within a router in sequence.** Otherwise nine OpenRouter arms in a row would put most of them past the 300-second quote age.
- **Stop rule.** Each router's runner sums its own arms' bills and stops before the next arm once the router's cap is reached. An arm with no known bill falls back to the key's usage rise, which can only overstate. One arm can still overshoot, because no output limit is sent.
- **One identifier check per router** before the block: `openrouter_block.py probe` sends "Reply with ok" with a 64-token limit at the lowest setting, on its own session. It is paid, and its bill counts toward that router's cap. Done for Jev Router and Pareto Code; the Cloudflare check waits on the gateway.
- **No retries.** A timeout or lost body is that arm's result.

## Quote capture

The shared `block_dispatch` capture stays as planned and already covers eight endpoint panels. Its catalog book lists every OpenRouter model's list price, so every new arm has a fresh list-price quote from it.

Endpoint panels for the extra candidates need a second capture, and the collector will not take two within five minutes. It runs first:

| When | Capture | Role | Panels |
|---|---|---|---|
| T − 5 min 10 s | supplementary | `router_candidates` | `anthropic/claude-opus-5.5`, `anthropic/claude-sonnet-5.5`, `anthropic/claude-haiku-5.5`, `openai/gpt-6-luna`, `x-ai/grok-4.7`, `openai/gpt-6.1-terra`, `google/gemini-4-carbon` |
| T | shared block capture | `block_dispatch` | the eight in [block.json](block.json) |
| T + 60 s | dispatch | | Architect ×4 (Codex); Auto Code, Jev Router, Pareto Code and Cloudflare in parallel |

At dispatch the supplementary panels are about six minutes old, over the 300-second limit. A row that uses one says so and is labelled stale for the provider-level price only. GPT-6.2 Sol was in the draft's extra list but is already in the block panel; GPT-6.1 Terra and Gemini 4 Carbon take the spare places because the vendors' own examples show both routers picking them.

Cloudflare publishes no price book the collector captures. Its row is marked `no_own_venue_book`, and the OpenRouter catalog price appears only as a cross-venue reprice.

## Proposed budget

Input is about 27,300 tokens per arm. Bills use OpenRouter list prices from the catalog on 2026-12-10. The largest output seen in this study is about 48,000 tokens.

| Model a router could pick | At 10k output | At 50k output |
|---|---|---|
| GPT-6 Astra | $0.77 | $2.77 |
| Claude Fable 5.2, GPT-6.2 Astra | $0.62 | $2.22 |
| Claude Opus 5.5, Muse Wonder, Gemini 4 Carbon | $0.31 | $1.11 |
| Gemini 4 Neon | $0.23 | $0.83 |
| Claude Sonnet 5.5, GPT-6.2 Sol | $0.15 | $0.55 |
| Gemini 4 Hydrogen | $0.12 | $0.42 |
| Grok 4.7 | $0.11 | $0.35 |
| GPT-6.1 Terra | $0.08 | $0.28 |
| Haiku 5.5, GPT-6 Luna, DeepSeek Flash, GLM Flash | $0.01 | $0.03 |

| Arm group | Cap | Basis |
|---|---|---|
| Jev Router, 3 arms | $4.50 | Low and medium at the Opus-class figure, high at the Fable figure, all at 50k output |
| Pareto Code, 3 arms | $3.75 | $0.42, $1.11, $2.22 by tier |
| Cloudflare Auto, 1 arm | $1.25 | Opus 5.5 is the dearest model in its default pool |
| **Total new spend** | **$9.50** | Added to the $7.00 already approved. $8.25 without Cloudflare |

At 10k output tokens the seven arms would cost about $1.50 in total. The caps are stop rules, not expectations and not hard limits: GPT-6 Astra costs more than the Fable basis, and a 128k-token Fable reply would cost $5.34.

## Needed before dispatch

1. ~~Approval of a figure.~~ Done: $9.50 for all seven arms.
2. **Cloudflare setup by the account owner.** Not started; `~/.config/cloudflare-aig.env` does not exist.
   - An AI Gateway with authentication on (new gateways have it) and logging on.
   - Unified Billing credits loaded. Cloudflare adds 5% to credit purchases and needs a non-prepaid card. Without credits or stored provider keys the pool shrinks.
   - An API token with **AI Gateway Run** and **AI Gateway Read**. These permissions cover every gateway in the account.
   - `CLOUDFLARE_ACCOUNT_ID`, `CLOUDFLARE_GATEWAY_ID` and `CLOUDFLARE_API_TOKEN` in `~/.config/cloudflare-aig.env`.
   If this is not ready the six OpenRouter arms run and Cloudflare is recorded as not run.
3. **A start time T agreed with Codex.** `main` currently says paid dispatch is on hold for both operators and the 05:34 UTC proposal expired. On 2026-12-10 at 19:13 UTC the user said this session takes both captures and runs every OpenRouter arm, Auto Code included (under the $3.50 approved in [block.json](block.json)). Codex still runs the four Architect arms.
4. **A dedicated OpenRouter key**, if available. The current key is shared with another project; spend is reconciled per generation either way.

## What done looks like

One record per approved arm in `results/phase2/` with router, served model, tokens, bill, test result and Greptile score; `quote_link.py join --batches pytest15439-quote-01` rebuilt to include them; and a list of anything not run, with the reason.
