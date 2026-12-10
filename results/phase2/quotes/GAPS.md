# Remaining evidence gaps: native-routing blocks, replicate 1

Status on 2026-12-10 03:45 UTC for [the joined table](QUOTE-JOIN.md). Each gap says who can close it. None of these is filled by assumption in the table.

## Charges and outcomes

| Gap | Effect in the table | Owner · next step |
|---|---|---|
| Architect astropy14369 economy (`6dfd47e4fee94a29889e0761584516a6`) and premium (`2e9cf9a3030c4f47b1b63f9c5d935cbe`) returned HTTP 524 after ~125 s with no receipt or job ID | Charge unknown. Economy and premium spend per solve, and the 14369 Architect block total, stay unresolved | Codex · look these request IDs up in Architect's billing or activity view; record a settled charge or "not billed" with its source |
| OpenRouter astropy14369 low (`gen-1796864722-YI1TMb9xjUX6yeQ4bI9D`): the response body was overwritten before extraction | Charge known ($0.415533, generation record). Tier, patch, tests and review stay null; counted as a failed first attempt for spend and an unsolved one for solve rate | None. The body cannot be recovered; the duplicate dispatch is not a substitute |
| Architect astropy14369 cheapest (aplomb-1): the bill ($0.000100947 before promotion) is below the quote-implied cost ($0.000250), and the itemised split exceeds the charge by `cap_held_usd` | Shown as a rate match with an unexplained bill difference | Codex · ask Architect whether the charge was held at the buyer cap and what was delivered |
| Reasoning tokens unreported for Architect premium (claude-fable-latest, all three) and cheapest xarray (solar-mini-4.5) | Reasoning-per-solve is unreported or a lower bound | Codex · check whether the receipt or response usage carries them |

## Quote linkage

| Gap | Effect | Next step |
|---|---|---|
| All 21 attempts predate coordinated cross-venue captures | No row is a prospective quote experiment | `astropy14365-quote-02` is the first linked block (below) |
| Architect rows rely on the offer book the Architect runner saved about 25 s before sending, plus a request-file write time ([Codex's reconciliation](../../reconciliation/architect-native-01/)) | Ages are 24–28 s and every matched ask was unexpired at dispatch. These are runner-side books, not collector captures. The scheduled archive alone would have been 14–22 min old with every ask expired | None for replicate 1 |
| Architect astropy14365 cheapest (DeepSeek V4.1 Flash 1017 via marin) bills at $0.0198 / $0.0792 per 1M; the nearest ask is $0.02 / $0.08, 1.0% higher | Identity `no_listed_offer_at_billed_rate` under the 0.5% tolerance; Codex's looser list match counts it | Ask Architect whether supplier discounts apply below the public ask |
| Architect receipts do not echo the requested policy, and public asks carry no supplier ID | Policy is "requested only"; provider identity cannot be checked against quotes | Ask Architect whether a response header or receipt field carries the applied policy |
| OpenRouter: no endpoint panel covered the selected models (Gemini 4 Neon, Gemini 4 Hydrogen, Muse Wonder); dispatch times to the second | Catalog-only; provider-level price unobserved | The Auto Code capture for the next arms covers all eight selected models. Gemini 4 Neon lists five endpoints across Google and Google AI Studio (flex, standard, priority); the join picks the served one by billed rate |
| `claude-fable-latest` → `anthropic/claude-fable-5.2` alias is inferred from matching list prices | Cross-venue repricing for premium rests on that assumption | Labelled in `model-aliases.json` |
| No row carries hardware evidence | Nothing about hardware can be inferred | None: provider, latency, reasoning and price cannot identify a GPU |

## The quote-linked replicate in progress: `astropy14365-quote-02`

- Codex took capture `20261210T033604Z-458cd9` at 03:36:04–03:36:07 UTC (8 feeds: three books and five OpenRouter panels) and dispatched all four Architect arms at 03:36:34.6–03:36:35.4 UTC. Results: premium 9/9, balanced 8/9, cheapest 8/9, economy HTTP 524 with an unknown charge.
- Joined in memory against that capture, the Architect books were 30.3–31.0 s old at dispatch, and every bill matched an unexpired ask (balanced's Kimi ask expired 9 s after dispatch). This validates the linkage, but the four records leave `quote_capture_run_id` and `quote_manifest_sha256` null. Codex should fill them from [the ledger](astropy14365-quote-02.json) before the block is joined.
- **The Auto Code arms are not dispatched.** Codex's capture is now older than the 300 s limit, so arms sent against it would be labelled stale. The [handoff](https://github.com/anranga95/liquid-inference-router-eval/blob/main/handoffs/phase2-astropy14365-quote-02-auto-code.md) proposes one new capture (`role: openrouter_dispatch`, all eight panels) immediately before the three Auto Code arms. The block is therefore split in time across venues and must be reported that way.
- A second HTTP 524 on Architect economy (now 3 of 6 economy/premium cells on Astropy) is itself a reliability finding. Its charge is unknown.

## Spend reconciliation

- OpenRouter key usage today is $2.5446465 = nine counted Auto Code first attempts ($2.1341195) + two duplicate low-tier dispatches ($0.410527). Account-level usage is $0.061021 higher; that spend is on another key and is not attributed to this study.
- The Architect xarray $2-cap calibration ($0.092389732) and the two duplicates are separate spend lines, outside every rate and ratio.
- Out of scope here: the 77 archived December requests and the five historical Architect-balanced / OpenRouter general-Auto Kimi pairs.

## Collector

- The Mac mini runs collector `46ec488`; its auto-update to `ad5b492` (10-minute text books) was rejected because `test_same_host_requests_are_paced` failed on the mini. Scheduled text books stay at 15 minutes until that is fixed. Coordinated captures work on `46ec488` (verified below).
- The laptop's older archive job still runs beside it. This join used the laptop archive (`Markets/3-Index/research/inference/history`).
- Claude's preflight verification capture: `astropy14365-native-02-preflight`, run `20261210T033024Z-dbca46`, exit 0, 11 of 11 feeds saved between 03:30:24.48 and 03:30:29.37 UTC, manifest SHA-256 `dbb5767e…1f81`, every book hash verified by `quote_link.py`. Mini clock minus laptop clock: +0.15 s (0.21 s round trip). [Ledger](astropy14365-native-02-preflight.json) · [mirrored capture](captures/experiments/astropy14365-native-02-preflight/). This capture is verification only; no attempt uses it.

## What these runs cannot show

Reported reasoning tokens help explain a bill. They do not show that extra reasoning, a different model, a different provider or different hardware caused a cost or an outcome. Three tasks per arm is descriptive. Greptile gave 5/5 to every reviewable patch, including ones that failed tests, so it separated little here.
