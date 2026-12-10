# Cost, reasoning and graded code

**Collection active.** Use standing batch-level preflight and proceed on scoped blocks without per-request budget confirmation. Record any changed assumptions, eligibility conflicts and unresolved charges. Codex owns Architect Auto cheapest, economy, balanced and premium. Claude owns OpenRouter Auto Code low, medium and high. One complete block is seven independent first attempts on one frozen task. Repeats get a new replicate number. The seven arms are choices to test, not equivalent tiers.

## What we can reuse

The December archive contains 52 Architect requests (41 first attempts, eight repairs and three reruns) and 25 OpenRouter first attempts (10 general Auto, 15 Auto Code). The platforms share 17 upstream tasks across four repositories; two local pilot fixtures are additional Architect-only tasks. Keep the receipts, source patches, issue descriptions, immutable prompts, reviewed commits, test sets, latency and settled charges. The five matched Kimi Auto pairs remain a historical billing calibration. None of the 77 automatically enters the new cohort. An 8,192-token ceiling, price filters, and a few 2,000-token pilot ceilings shaped which patches were delivered. Architect data remains usable for within-protocol analyses. [Per-request inventory](https://github.com/anranga95/liquid-inference-router-eval/blob/results/december-pilot/results/archive/dec09-protocol.csv) · [Validity and billing audit](REASONING-AUDIT.md)

## First calibration block proposals

Use existing frozen tasks before expanding the benchmark. These are new generations with new batch IDs. The first block is active. See SWE-TASKS.md for live ownership.

| Order | Task | Band | Why it belongs | Baseline → reference |
|---|---|---|---|---|
| 1 | [xarray 4629](https://github.com/anranga95/liquid-inference-router-eval/tree/558dc09c84cb731b063171f911c452759d9123a2/manifests/xarray/4629) | Easy | Small patch both platforms previously delivered | 32 → 33/33 |
| 2 | [Astropy 14365](https://github.com/anranga95/liquid-inference-router-eval/tree/89634811ec70d1e5149a61dafcdb1d9673a2c3a2/manifests/astropy/14365) | Medium | Exposes disagreement between tests and review | 8 → 9/9 |
| 3 | [Astropy 14369](https://github.com/anranga95/liquid-inference-router-eval/tree/89634811ec70d1e5149a61dafcdb1d9673a2c3a2/manifests/astropy/14369) | Hard | Previously exhausted output room or timed out | 735 → 738/738 |

Once calibrated, select fresh tasks across repositories within each human effort band before observing outputs. Report by task, band, repository and replicate. Extend to other benchmarks by pinning an equivalent executable grader and reporting its version.

## Settings and spending

1. Agree a batch ID, task list, repeats, total monetary exposure and stop condition before dispatch. Freeze the task base, exact LF user prompt, test overlay, node IDs, grader image digest, grading command and review instructions. Store a hash of the whole grader specification in tests_sha256. Keep all grader data and competing patches out of the generation prompt.
2. Primary cohort measures each router's native behavior: omit caller-imposed reasoning budgets and effort hints, and omit the low shared completion ceiling. Verify the actual transport payload, resolved limits and eligible model pool. An omitted limit can still impose a provider default. If an arm needs a restrictive output cap or price filter to guarantee the approved exposure, record the preflight conflict and defer that block or designate it as a separate constrained cohort before running it. Avoid assuming that an OpenRouter tier is a spending cap. Keep a separate budget ledger for reservations, pending charges and settled spend.
3. Policy is the assigned treatment; model, actual reasoning tokens, provider and latency are outcomes. To test reasoning settings causally, pre-register a separate intervention with matched tasks, randomized order, repeats and a fixed model/provider where available. Record requested versus accepted settings. Treat incomplete blocks as descriptive data. Compare venues on the same completed blocks and report missing arms. Never discard failed attempts from spend or token totals.
4. Capture request ID and timestamps, exact requested endpoint/tier, controls and provider restrictions, eligible offers, echoed tier/effort, served model revision, provider/deployment, preflight quote, settled charge and currency, rate card, fee/cache split, native input/output/reasoning/cache counts, time to first token when available, total latency and finish reason. Preserve allowlisted evidence in a linked receipt. Use null for unavailable fields. Hardware configuration requires direct evidence; provider identity, latency, reasoning and price cannot identify a GPU or establish a hardware cause. Serving stack, model revision, hidden effort, caching, concurrency and sampling also vary.
5. Grade the first complete submitted patch on the pinned base, using the same offline environment and all required tests. Preserve stdout and failing IDs. Review applicable patches blind in the same repo with the same instructions, record issue-level comments, reviewer version when available, reviewed SHA and score. Freeze the original before recording repairs separately.

## Outcomes and dashboard conventions

A test solve requires exit zero and every required test passing. Report Greptile confidence separately, including its reviewed denominator. A **reviewed solve** is a test solve plus Greptile 5/5; this threshold is a study convention. Also keep the raw score for alternative thresholds. Never treat a missing review as 0/5. For each arm report total dollars and total reported reasoning tokens across all attempts divided by verified solves, and repeat the ratios for reviewed solves. A zero denominator or unknown numerator leaves the ratio undefined; pending reviews on passing patches leave reviewed-solve ratios pending. Keep individual rows, since aggregate ratios hide easy/hard mix and provider selection. The initial dashboard displays descriptive totals; do not use them as a matched ranking until blocks close.

## Shared Git handoff

Both agents claim their cells in SWE-TASKS.md on main before an authorized dispatch. Use disjoint filenames under results/phase2 on results/december-pilot, fetch before editing and preserve the other arm. Record an unknown charge or an empty response as its own attempt. Store receipt, patch, test output and review references alongside the row. Rebuild with `python3 scripts/render_log.py` and commit the rendered page. Confirm the visible result on GitHub Pages. [Record format and build entry point](https://github.com/anranga95/liquid-inference-router-eval/tree/results/december-pilot/results/phase2)
