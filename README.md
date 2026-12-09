# OpenRouter Auto Code low and medium: pytest round one (7205 / 10051 / 5631)

This batch is six independent first attempts on `openrouter/auto-code`, one at `cost_tier: "low"` and one at `"medium"` per task. Inputs come from commit `c49b4fc1f49f145da1be9b8f4a80a8eb9fc5026b`.

## Results
| Task (band) | Tier requested → echoed | Model / provider | Generation ID | Client time | Input / output / reasoning tokens | Finish | Billed $ | Outcome | Tests | Greptile |
|---|---|---|---|---|---|---|---|---|---|---|
| 7205 (easy) | low → `auto-code-low` | deepseek-v4.1-flash / Makora | gen-1796851522-50t25G9YdOHeSCh6JSCG | 43.8 s | 1,969 / 8,192 / 8,060 | length | 0.00684895 | diff cut off at the limit (no complete fenced block) | unrun / 26 | none |
| 7205 (easy) | medium → `auto-code` | deepseek-v4.1-flash / Baidu | gen-1796851597-4L1AvKlCVQfsfovXagv8 | 7.6 s | 1,969 / 2,291 / 2,096 | stop | 0.001095912 | **solved** | 26 / 26 | [5/5](https://github.com/anranga95/liquid-inference-router-eval/pull/45) |
| 10051 (medium) | low → `auto-code-low` | deepseek-v4.1-flash / StepFun | gen-1796851612-NhmMEZK15mxaM1XlcfAG | 24.6 s | 7,513 / 8,192 / 8,192 | length | 0.004229505 | empty response | unrun / 16 | none |
| 10051 (medium) | medium → `auto-code` | deepseek-v4.1-flash / Alibaba | gen-1796851697-eLA9WcrkJGyOinRGNx4I | 36.7 s | 7,513 / 8,192 / 8,192 | length | 0.003412687 | empty response | unrun / 16 | none |
| 5631 (medium) | low → `auto-code-low` | inkling-2-small / Cloudflare | gen-1796851796-HILrt3yLe3tt6KhRm4JV | 21.5 s | 3,870 / 4,467 / 3,641 | stop | 0.002814 | **solved** | 16 / 16 | [5/5](https://github.com/anranga95/liquid-inference-router-eval/pull/46) |
| 5631 (medium) | medium → `auto-code` | deepseek-v4.1-flash / Relace | gen-1796851914-9vBT3DKVaQr8gfKpvZWh | 8.7 s | 3,206 / 2,651 / 2,651 | stop | 0.00113131 | empty response (all output was reasoning) | unrun / 16 | none |

- **Tiers:** all six are confirmed by the `jev-router` stage. Low echoes `auto-code-low`, and medium echoes `auto-code`, which is Auto Code's default policy.
- **Spend:** $0.019532364 in total. The key's usage rose by exactly this amount. For 7205-medium and 10051-medium, the response's `usage.cost` differs from the generation record in the 10th decimal place.
- **Routing:** policy `jev-code-edit-weights-20261208`, with a 19-model pool. Every tier resolved the same candidates, all at `high` effort: deepseek-v4.1-flash, inkling-2-small and kimi-k3.1-pro. Kimi's selection probability was 0.00 at low and 0.03 at medium.
- **Late generation record:** the record for 5631-low was not available within the 90-second post-call window. It was re-fetched afterwards (`generation_record_refetched_utc` in its receipt) and matches the response's `usage.cost`.

## Controls (same grader, same image)
| Task | Baseline | Reference (src/ files from the upstream PR) | Manifest baseline / gold |
|---|---|---|---|
| 7205 | 16/26 | 26/26 | 16 / 26 |
| 10051 | 15/16 | 16/16 | 15 / 16 |
| 5631 | 15/16 | 16/16 | 15 / 16 |

## Method
- **Prompts:** `prompt.txt` sent as one UTF-8 user message. Its SHA-256 was asserted against the handoff before dispatch; it equals the Architect `prompt_sha256` for every policy. Base and test hashes match too.
- **Request:** `max_tokens` 8,192, a fresh `session_id`, no tools, no reasoning field, no retries. The provider filter is the same for both tiers on every task: `provider.max_price` with prompt ≤ $0.90/M and completion ≤ $8.50/M; request, image and audio fees at $0; `perplexity/*` excluded. The worst case per call is $0.0771 for 7205, $0.0993 for 10051 and $0.0821 for 5631, and $0.517 for all six. The input bound is the prompt's bytes plus 1,500 tokens.
- **Grading:** the first complete fenced diff block is extracted. It must touch only `src/` and apply with `git apply --recount`. Grading uses the pinned `linux/amd64` image with `--network none`. Inside it, the base is reset, the candidate applied with `git apply --recount`, then `test.patch`, the `testbed` environment activated, and `python -m pytest -rA --tb=short -q` run with each required ID as a separate argument. A solve requires exit code 0 and every required ID passing.
- **Reviews:** blind PRs against `openrouter/pytest-round1/baseline-<n>`. Each baseline holds the pinned file and the license, byte-identical to Architect's review baselines. The PR text is identical to Architect's PRs #40 and #44. Each PR is closed after capture, and its branch is kept.

No deviations from the handoff.
