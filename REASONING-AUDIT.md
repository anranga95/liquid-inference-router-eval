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
