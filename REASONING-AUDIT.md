# December 9 reasoning-control audit

**Decision:** Pause new crossover tasks. Archive the headline venue rankings and retain all request-level evidence. The completed pytest crossover is included. The [77-row inventory](https://github.com/anranga95/liquid-inference-router-eval/blob/f20adc0/results/archive/dec09-protocol.csv) links 52 Architect requests and 25 OpenRouter generations to the original ledgers. The [Claude audit](handoffs/codex-reasoning-audit.md) raised the hypothesis. No inference was purchased for this review.

## What remains usable

| Evidence | Use |
|---|---|
| All settled costs, wall times, selected models, output and finish fields | Describe what happened under that request envelope. Keep empty and truncated generations in its cost and solve denominator. |
| Applied patches, pinned grader results and commit-matched Greptile reviews | Report test success and reviewer opinion separately. Reuse prompts and tests. The #13398 reference itself missed one test; #1308 broader suites used different Python versions. |
| Original matched first attempts | Historical end-to-end performance at the shared output ceiling and platform-specific spending restrictions. Archive both aggregate rankings for claims about intrinsic venue quality, reasoning efficiency or equal model pools. |
| Length stops, empty stops and inapplicable diffs | Keep these as distinct delivery outcomes. No executable patch means tests unrun. The 8,192-token ceiling was binding for length stops; recovery at another ceiling is unmeasured. |
| HTTP 503/524 with unknown charge | Keep as availability observations and report spend as unresolved. Exclude from settled-cost matched pairs. |
| Pilot requests, retries and repairs | Separate protocol groups; retries and review- or traceback-informed repairs have different inputs or opportunity counts. |

## Receipt checks

* All 52 saved Architect payloads omit an explicit reasoning setting. Forty-two specify 8,192 completion tokens; ten early calls specify 2,000. There are 41 first attempts, eight repairs and three reruns when the two pilot reruns and timeout retry are identified. The audit's 44 includes reruns. Of 13 length stops, 11 occurred at 8,192 and two economy pilots at 2,000.
* The seven OpenRouter batch ledgers total 25 requests, nine solves and 16 unsuccessful attempts. Eleven of those 16 ended at length, including nine Auto Code calls. The ledgers report 7,110–8,193 reasoning tokens on those eleven; retain the provider-reported one-token discrepancy. One other generation stopped with no visible output. Four unsuccessful attempts completed with visible output. The client scripts set max_tokens to 8,192 without a reasoning override. All 23 populated routed-effort fields say high; two are missing.
* The 2/9 versus 5/9 headline quoted in the handoff is not the current denominator. The final dashboard cohort after pytest has 12 balanced/Auto Code medium pairs, 11 with both charges settled. Regardless of that denominator, the groups differ in effort selection and model eligibility.
* The pytest #7205 comparison shows the limits of a one-factor explanation. Both Auto Code tiers selected DeepSeek V4.1 Flash. Low ran out of tokens and medium solved, with a different serving provider. On #5631 medium the model stopped empty after 2,651 reasoning tokens, well below the ceiling. [Pytest source ledger](https://github.com/anranga95/liquid-inference-router-eval/blob/c1b08c84258a7e2c9dbc66b2e188970115ef1bf4/README.md)

## Same-model cost evidence

Matched Kimi K3.1 Pro, OpenRouter Auto medium versus Architect balanced. Each cell shows reported reasoning tokens and billed USD. All five OpenRouter generations used more reasoning; four cost more. Prices, provider, caching, visible output and realized effort can vary. A causal fraction of the cost gap requires billing-component reconciliation or a controlled replay.

| Task | Architect | OpenRouter |
|---|---:|---:|
| more-itertools 1308 | 125 / 0.00407 | 430 / 0.01056 |
| more-itertools 1344 | 452 / 0.00634 | 2,963 / 0.02658 |
| Astropy 14309 | 276 / 0.00371 | 1,089 / 0.01063 |
| Astropy 12907 | 69 / 0.00549 | 361 / 0.00499 |
| Astropy 13398 | 241 / 0.01405 | 3,297 / 0.03664 |

## The November budget episode

The November 14 v6 saved request 1197cb9895504a6fa168837b5239bf23 sent liquid.auto:economy with reasoning.budget_tokens=4000 and omitted the overall output limit. Its response identifies deepseek-v4.1-flash-1017:thinking and reports 18,258 reasoning tokens of 19,842 completion tokens. That is 4.56 times the requested reasoning budget. November 13 v4b also recorded 12,014 and 14,299 versus 4,000. This is direct evidence that the tested LI path did not enforce a hard per-request reasoning ceiling for that deployment. Attribution to exchange forwarding, provider enforcement or token accounting remains open. Kimi's reported zero under a budget is consistent with staying below it, but cannot establish enforcement.

The v6 remedies yielded zero empty answers among 78 completed requests out of 84 attempts, versus 32 empties in 56 earlier requests at 1,500 and nine in 56 at 16,000. The remedies combined a changed overall ceiling with either an explicit budget or an exclusion of thinking variants. The earlier gains cannot be assigned to one parameter or transported directly to December SWE tasks.

## Controls and next decision

* **Architect:** The November named policies rejected low/medium reasoning effort; bare Auto sometimes fell back to price ranking. The current docs say an omitted output limit starts at 32,768 and can halve down to 1,024 to fit a cap or balance. An explicitly set limit stays fixed. A native dollar cap can still affect offer eligibility. Record effective limit and offer pool when available. [Architect errors and limits](https://liquidinference.ai/docs/errors.md) · [Auto policy](https://liquidinference.ai/docs/auto.md)
* **OpenRouter:** Jev selects effort. An effort hint can be overridden and reasoning.max_tokens is unsupported (documented HTTP 400). The experiment's dollar bound couples input and output price filters to token limits. At the observed $8.10/M output rate, reserving 16,384 output tokens alone requires $0.13271 before input. Raising the ceiling under $0.10 changes eligible providers or models whenever the bound rules them out. [Jev reasoning controls](https://openrouter.ai/docs/guides/routing/routers/jev-router.md) · [Claude's cap audit](handoffs/codex-reasoning-audit.md)
* **Before spending:** Reconcile billed input, cached input, visible output, reasoning, rates and provider on the five Kimi pairs. Record any unitemized residual. Distinguish requested effort, router-selected effort, server-reported reasoning usage, output ceiling, accepted cap and eligible pool. Missing telemetry stays unknown.
* **Then, if approved:** Pick one prior length stop and one successful control. First vary only the effort hint on OpenRouter at fixed price filters and total ceiling. Separately test Architect budget omission versus 4,000 at a fixed explicit ceiling and policy, verifying accepted model and actual reasoning. Repeat with a pinned model/provider where possible to isolate enforcement from routing. A larger-ceiling experiment needs a separate budget decision if the original provider pool cannot be preserved. Keep those experiments separate from the archived cohort.

## Five-pair billing reconciliation

Read-only follow-up. These five historical Kimi K3.1 Pro pairs used OpenRouter Auto medium and Architect balanced. The future OpenRouter scope is Auto Code configuration only. Collection remains paused.

| Contribution to OpenRouter minus Architect bill | USD |
|---|---:|
| Extra reasoning tokens | +0.037054627 |
| Difference in non-reasoning output volume | −0.000282077 |
| Difference in native input volume | −0.000101321 |
| Difference in effective input and output rates | +0.019083447 |
| Cache-read discount | −0.000009344 |
| Settlement rounding | −0.0000000009 |
| **Settled gap** | **+0.055745331** |

Architect charged $0.033659635 and OpenRouter charged $0.089404966. Reasoning counts were 1,163 and 8,140; remaining output tokens were 2,502 and 2,449 respectively. The raw difference in dollars allocated to reasoning at each side’s own rate was $0.063022413; it already includes a pricing effect and must not be added to the rate row.

For each token class the symmetric price–quantity decomposition values the quantity difference at the arithmetic mean of the two realized rates, and the rate difference at the arithmetic mean quantity. This splits the price × quantity interaction evenly. Treating all extra reasoning as billed at the Architect rate instead assigns it $0.017580283; at the OpenRouter rate it gets $0.056528972. These are attribution conventions, not confidence intervals. There is no observed bill for the counterfactual.

Architect's settled input/output split includes its fee. Its single served provider was DreamcatcherAI. OpenRouter's completion and prompt cost details come from the response, with the final total from the generation record. Input was approximately $1.68/M on Architect versus $0.2403–0.253/M on OpenRouter. Output was approximately $2.52/M versus $8.10–8.1523/M. Four OpenRouter calls used Wafer and one used Relace. For the two Wafer calls with 64 cache-read tokens each, the calculation uses Wafer's uncached $0.253/M rate observed on the other two calls and attributes the prompt-charge shortfall to caching. No cache writes were reported. Reasoning and remaining completion tokens share the realized output rate; there is no separate reasoning line price in these bills. Rates include any embedded venue fees and provider terms. The evidence cannot separate those commercial effects or identify why the router/model used more reasoning.

[Per-pair dollar decomposition, token counts, provider rates and receipt references](https://github.com/anranga95/liquid-inference-router-eval/blob/9ed927a/results/archive/kimi-five-costs.csv)
