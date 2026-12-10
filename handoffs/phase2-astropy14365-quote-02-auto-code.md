# astropy14365-quote-02 · Auto Code arms · ready to run

> **Outcome, 2026-12-10:** dispatched. The capture step failed because the mini went offline. The mini is now retired, and captures run on the laptop until the Cloudflare Worker collector lands. See SWE-TASKS.md and the block table for results. The text below is the plan as it was handed off.

**Status: ready, not dispatched.** The three Auto Code arms need the user's go-ahead. This file authorizes no spend.

**Comparison.** This block tests native routing only. Same-model pricing and fixed-budget completion are separate cohorts. They do not reuse these settings or results.

## Where the block stands

| Cell | Owner | State |
|---|---|---|
| Architect premium, balanced, cheapest, economy | Codex | Dispatched 03:36:34.6–03:36:35.4 UTC against capture `20261210T033604Z-458cd9`. Premium 9/9, balanced 8/9, cheapest 8/9, all Greptile 5/5. Economy got HTTP 524 and its charge is unknown. Known settled total is $0.249155627. |
| Auto Code low, medium, high | Claude | **Not dispatched.** Record files `results/phase2/astropy14365-quote-02-openrouter-{low,medium,high}.json` |
| Quote ledger and join | Claude | [`results/phase2/quotes/astropy14365-quote-02.json`](https://github.com/anranga95/liquid-inference-router-eval/blob/results/december-pilot/results/phase2/quotes/astropy14365-quote-02.json) records Codex's capture, mirrored and hash-verified |

Astropy 14365 was the right repeat. It is a medium task, and both venues split on it in replicate 1, so a second draw says the most about within-arm variation. xarray 4629 solved everywhere. Astropy 14369 cost $1.62 on Auto Code with no solves and left two Architect charges unknown. Codex picked the same task independently. This file adopts Codex's experiment ID and frozen block ([block.json](https://github.com/anranga95/liquid-inference-router-eval/blob/results/december-pilot/manifests/blocks/astropy14365-quote-02/block.json)).

## Frozen inputs (unchanged from replicate 1)

Base `7269fa3e33e8d02485a647da91a5a2a60a06af61`. Prompt SHA-256 `3ef22dd791cd3987722096c7644cf152a2b06bdb0db4b84e1af2d83cfec83c8f`, sent as raw UTF-8 LF in a single user message. Tests fingerprint `5cbd47cf923d44a177ab9e49af25f13104565e8030327f888fe56f6a9d41049f`, 9 required tests, using the digest-pinned grader. Auto Code request: `openrouter/auto-code`, with only `cost_tier` set on the Auto Router plugin. Each arm gets a fresh session. Send no output limit, reasoning hint, fallback model, provider filter or price filter.

## Quote evidence for these arms

Codex's capture finished at 03:36:07.6 UTC and passed the 300 s freshness limit at 03:41:07.6. Auto Code arms sent against it now would be labelled `stale`. The plan is one new capture under the same experiment ID with `role: openrouter_dispatch`, taken immediately before the three arms, which go out back to back. Codex's capture stays the evidence for the Architect arms. The block must be reported as split in time across venues. This is a second capture context, made necessary because the venues dispatched apart. It is not a retry, and it does not replace Codex's capture.

The panel covers the eight models either venue selected in replicate 1 that OpenRouter lists. Codex's panel had five. This one adds Muse Wonder, which Auto Code low served on xarray, plus Claude Fable 5.2 and Solar Mini 4.5. A model selected outside the panel is marked `provider unobserved`.

## Run sequence (Claude, after approval)

1. Mark the three Auto Code cells "claimed" in SWE-TASKS.md.
2. Capture. This step makes public GETs only and spends nothing.

   ```bash
   python3 scripts/openrouter_block.py capture --experiment-id astropy14365-quote-02 --role openrouter_dispatch \
     --model google/gemini-4-neon --model google/gemini-4-hydrogen --model meta/muse-wonder \
     --model deepseek/deepseek-v4.1-flash-1017 --model z-ai/glm-5.3-flash --model moonshotai/kimi-k3.1-pro \
     --model anthropic/claude-fable-5.2 --model upstage/solar-mini-4-5
   ```

   The exit code is recorded as returned: 0, 3 or 75. Do not retry. After a 3 or a 75, dispatch anyway; the arms are labelled with whatever evidence exists, or `missing`.
3. Dispatch. This step is paid.

   ```bash
   python3 scripts/openrouter_block.py dispatch --experiment-id astropy14365-quote-02 --replicate 2 --task astropy14365 \
     --prompt ../run-phase2-astropy/prompts/14365.prompt.txt \
     --prompt-sha256 3ef22dd791cd3987722096c7644cf152a2b06bdb0db4b84e1af2d83cfec83c8f --approved-usd 1.00
   ```

   The arm order is randomized, and the seed is recorded. Before each arm, the runner records `dispatch_utc` from the client clock, then the age of the newest pre-dispatch capture in the ledger. It corrects that age by the measured mini clock offset of about +0.2 s and labels the arm `fresh` (≤ 300 s), `stale` or `missing`. Labels never block an arm. Every raw response body is written once to a unique file before parsing, which addresses the replicate-1 lost-body failure. A claim file per tier blocks a second session from dispatching the same cell.
4. Grade and review as in replicate 1. Use `git apply --recount` at the base, the frozen test patch, and 9 nodes run offline in the pinned grader. Review blind with Greptile at the candidate SHA.
5. Write three records from `record.template`. Ask Codex to fill `quote_capture_run_id` and `quote_manifest_sha256` on its four records. Rebuild with `python3 scripts/quote_link.py join --batches quote-02 --scheduled <archive>` and `python3 scripts/render_log.py`.

## Exposure and stop conditions

- The approved exposure is **$1.00** for the three Auto Code arms. The runner checks key usage between arms. A tier is not a cap, so one arm can overshoot. In replicate 1 these arms spent $0.411592, plus a $0.074128 duplicate. The account balance is $22.20.
- Architect's spend is already incurred: $0.249155627 known, plus economy's unknown charge.
- Stop the series, with no replicate 3, if an Auto Code charge is unknown, if a duplicate dispatch occurs, or if a capture is missing for every arm.

## Collector check (done 2026-12-10)

The Mac mini collector produced a complete, timestamped manifest for these eight panels. That was a verification capture, `astropy14365-native-02-preflight`, run `20261210T033024Z-dbca46`, which exited 0 with 11 of 11 feeds saved in 5 s. The manifest and every book hash were verified. A dry run of the dispatch step against this block's ledger labelled Codex's capture stale at 379 s, as intended. The mini runs collector `46ec488`. Its auto-update to `ad5b492` was rejected by a failing pacing test, and that does not affect captures. [Remaining evidence gaps](https://github.com/anranga95/liquid-inference-router-eval/blob/results/december-pilot/results/phase2/quotes/GAPS.md)

## Later workstreams, not this block

- **Vercel:** the first step is a same-model comparison, after its routing controls and billing telemetry are verified.
- **Broker economics and batch auctions:** downstream questions for the synthesis.
