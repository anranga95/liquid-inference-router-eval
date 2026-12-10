# Remaining evidence gaps: native-routing blocks, replicate 1

Status on 2026-12-10 04:20 UTC for [the joined table](QUOTE-JOIN.md). Each gap says who can close it. None of these is filled by assumption in the table.

## Charges and outcomes

| Gap | Effect in the table | Owner · next step |
|---|---|---|
| Architect astropy14369 economy (`6dfd47e4fee94a29889e0761584516a6`), astropy14369 premium (`2e9cf9a3030c4f47b1b63f9c5d935cbe`) and quote-02 economy (`c19b1cbfaf60426c935a47050bed4266`) returned HTTP 524 after ~125 s with no receipt or job ID | Charge unknown. Economy and premium spend per solve, and the 14369 and quote-02 Architect block totals, stay unresolved | Codex · blocked: the retained evidence supports neither a charge nor "not billed". Needs an Architect billing record linked to these request IDs |
| OpenRouter astropy14369 low (`gen-1796864722-YI1TMb9xjUX6yeQ4bI9D`): the response body was overwritten before extraction | Charge known ($0.415533, generation record). Tier, patch, tests and review stay null; counted as a failed first attempt for spend and an unsolved one for solve rate | None. The body cannot be recovered; the duplicate dispatch is not a substitute |
| ~~Architect astropy14369 cheapest (aplomb-1): bill below the quote-implied cost~~ **Resolved** (Codex, `e1381c5`) | The receipt shows a cap adjustment: the $0.000262185 input split less `cap_held_usd` $0.000161238 leaves $0.000100947, equal to `cap_usd`. A 100% promotion covered that, so the buyer settled $0. Aplomb returned `Yes (53%)` with one completion token, no reasoning tokens and no patch | None |
| Reasoning tokens unreported for Architect premium (claude-fable-latest, all three) and cheapest xarray (solar-mini-4.5) | Reasoning-per-solve is unreported or a lower bound | **Closed as unknown** (Codex, `c7d2071`, `e1381c5`, `cfca8eb`): no reasoning token count in response usage, exchange usage or job receipts. Fable responses carry reasoning text but no count; Solar returned 113 completion tokens with no breakdown |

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

## The quote-linked replicate: `astropy14365-quote-02`

[Block table](QUOTE-JOIN-quote-02.md) · [ledger](astropy14365-quote-02.json)

- **Architect (Codex):** capture `20261210T033604Z-458cd9`, then all four arms at 03:36:34.6–03:36:35.4 UTC. Quotes were 30.3–31.0 s old and fresh. Every bill matched an unexpired ask; balanced's Kimi ask expired 9 s after dispatch. Premium 9/9; balanced and cheapest 8/9; economy HTTP 524 with an unknown charge. Codex filled `quote_capture_run_id` and `quote_manifest_sha256` on all four records (`8f8cd5c`), so the join now reads the capture from each record rather than the ledger.
- **Auto Code (Claude):** the dedicated capture started at 03:57:21 UTC and failed. The collector host (Mac mini) lost network, with DNS already failing from about 03:50. The failure is recorded in the ledger and was not retried. Under the pre-registered rule, the arms were dispatched at 04:04:52 (high), 04:06:29 (medium) and 04:07:14 (low), in randomized order (seed 1324107381). They are labelled `stale` against Codex's capture, 1,727–1,870 s old. That capture still has endpoint panels for Gemini 4 Neon and Hydrogen. Both bills match the standard Google Vertex list price, although the Neon response reported `service_tier: provisioned`. Muse Wonder had no panel, so its provider price is unobserved. The laptop's scheduled catalog at 04:00:54 UTC is newer, but it is catalog only.
- **The block is split in time across venues,** about 28–31 minutes apart, and must be reported that way.
- **Auto Code results:** low (Muse Wonder) 9/9; medium (Gemini 4 Hydrogen) 8/9, failing `test_roundtrip[True]`, the same test Hydrogen failed in replicate 1; high (Gemini 4 Neon) 9/9. The high patch is byte-identical to the replicate-1 low and medium Neon patches. Generation charges total $0.288406. Greptile approved all three at 5/5 with no findings, including medium, which fails one pinned test.
- **Reliability:** Architect has timed out (HTTP 524) on 3 of its 12 Astropy cells: 14369 economy, 14369 premium and quote-02 economy. Economy timed out on 2 of its 3 Astropy cells. All three charges are unknown. (Corrected 2026-12-10: an earlier version said economy timed out on 3 of 6; Codex caught it.)

## Spend reconciliation

- **quote-02 Auto Code:** key usage rose from $2.736424513 before dispatch to $3.027133668 at 04:12 UTC, an increase of $0.290709155. The three generation charges total $0.288406, leaving $0.002303155 unexplained. No other call on this key is known. Re-check before closing the block. The runner's own end-of-run delta ($0.208098) was read before usage had settled.
  - **Re-check at 04:52 UTC:** key usage is $3.052569127, up another $0.025435459 since 04:12. The unexplained amount is now $0.027738614, which equals the key's daily usage ($2.860791114) minus the study's known charges today ($2.5446465 + $0.288406). The three generation records are unchanged ($0.157527, $0.050571, $0.080308, final). The block's runner wrote no other response or claim after 04:07. The Cloudflare collector reads only free catalog and endpoint listings. The gap therefore grew after the block ended and is not attributed to the three arms. Account usage minus key usage is still $0.061021, so the account and key rose together. Attribution needs the key's activity view: the API returns 403 to non-management keys. Owner: the user, in the OpenRouter dashboard's Activity page filtered to this key.
  - **Likely source, found 05:20 UTC:** another local project (a "comms village" agent experiment) loads the same key file (`Research/Inference/.env`). Its run log records 150 OpenRouter calls, and the log was last written at 04:57:59 UTC. Key usage kept rising after the study's last call: $3.221832266 at 05:15 UTC. That experiment logs no costs, so the amounts are not attributed. No study call is missing, and the three quote-02 generation records are final. From here on, study spend is reconciled from per-generation records, and the key delta is a secondary check only.

- OpenRouter key usage today is $2.5446465 = nine counted Auto Code first attempts ($2.1341195) + two duplicate low-tier dispatches ($0.410527). Account-level usage is $0.061021 higher; that spend is on another key and is not attributed to this study.
- The Architect xarray $2-cap calibration ($0.092389732) and the two duplicates are separate spend lines, outside every rate and ratio.
- Out of scope here: the 77 archived December requests and the five historical Architect-balanced / OpenRouter general-Auto Kimi pairs.

## Collector

- The Mac mini is retired from this study. It lost network around 03:50–04:00 UTC on 2026-12-10, in the middle of a capture. Whether that capture partly ran there is unknown. The collector is moving to a Cloudflare Worker. Until then, captures run on this laptop, the same machine that dispatches, which also removes the cross-host clock offset. No new capture infrastructure is being built in the meantime.
- Before the outage, the mini had auto-updated to `65fc202` at 03:37:44 UTC; that update fixed the pacing test. Codex's 03:36 capture ran on `46ec488`.
- The laptop's older archive job keeps running and is the scheduled source for these joins (`Markets/3-Index/research/inference/history`).
- Claude's preflight verification capture is `astropy14365-native-02-preflight`, run `20261210T033024Z-dbca46`. It exited 0, with 11 of 11 feeds saved between 03:30:24.48 and 03:30:29.37 UTC. Its manifest SHA-256 is `dbb5767e…1f81`, and `quote_link.py` verified every book hash. [Ledger](astropy14365-native-02-preflight.json) · [mirrored capture](captures/experiments/astropy14365-native-02-preflight/)

## What these runs cannot show

Reported reasoning tokens help explain a bill. They do not show that extra reasoning, a different model, a different provider or different hardware caused a cost or an outcome. Three tasks per arm is descriptive. Greptile gave 5/5 to every reviewable patch, including ones that failed tests, so it separated little here.
