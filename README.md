# OpenRouter Auto Code medium: Astropy round two (14995 / 14182 / 13579)

This batch is three first attempts on `openrouter/auto-code` with `cost_tier: "medium"`, which Auto Code runs as its default policy. Inputs come from commit `128730bf30983d53d916096b5b17a757032e46a9`. It is a two-policy batch: these tasks are excluded from the four-policy scoreboard.

## Results
| Task (band) | Request | Served model / provider | Generation ID | Client time | Input / output / reasoning tokens | Finish | Billed $ | Outcome | Tests | Greptile |
|---|---|---|---|---|---|---|---|---|---|---|
| 14995 (easy) | 14995-medium | inkling-2-small-20261107 / Cloudflare | gen-1796847797-WZZJcZBJYhuSzlEyOHRh | 36.7 s | 8,703 / 8,192 / 8,013 | length | 0.00540145 | empty response | — / 180 | none (empty) |
| 14182 (medium) | 14182-medium | inkling-2-small-20261107 / Cloudflare | gen-1796847847-SOSAWxEkclSgNZ5FoYtM | 56.6 s | 1,229 / 8,192 / 7,110 | length | 0.00428035 | empty response | — / 10 | none (empty) |
| 13579 (hard) | 13579-medium | deepseek-v4.1-flash-20261017 / Baidu | gen-1796847917-yyfER9Uk1SYxwozxMlU2 | 26.5 s | 4,401 / 8,192 / 8,193 | length | 0.003660744 | empty response | — / 41 | none (empty) |

- **Spend:** $0.013342544 in total. The key's usage rose by exactly this amount. For 13579, the response's `usage.cost` is $0.00366074476 against $0.003660744 in the generation record, a rounding difference.
- **Content:** every response returned `content: null`, because all 8,192 completion tokens went to reasoning. For 14182 the provider reported 7,110 reasoning tokens but returned no content.
- **Routing:** each response's `jev-router` stage echoes `cost_tier: auto-code` under policy `jev-code-edit-weights-20261208`, with routing reason `initial` and a 19-model pool. The resolved candidates were the same for all three tasks, each at `high` effort:

  | Candidate | Selection probability |
  |---|---|
  | inkling-2-small | 0.50 |
  | deepseek-v4.1-flash | 0.47 |
  | kimi-k3.1-pro | 0.03 |

  Other models that passed admission but were not resolved: gpt-6-luna and claude-haiku-5.5. Not admitted: kimi-k3.1-pro at low effort (`tier`) and glm-5.3-flash (`model_exclusion`).

## Controls (same grader, same image)
| Task | Baseline | Reference (production files from the upstream PR) | Architect balanced |
|---|---|---|---|
| 14995 | 179/180 | 180/180 | solved 180/180 |
| 14182 | 9/10 | 10/10 | 9/10 |
| 13579 | 40/41 | 41/41 | solved 41/41 |

## Method
- **Prompts:** `prompt.txt` sent byte-for-byte as one user message. Before dispatch, the script asserted that each message's UTF-8 SHA-256 matches the Architect balanced `prompt_sha256`.
- **Budget:** `provider.max_price` with prompt ≤ $0.90/M and completion ≤ $8.50/M; request, image and audio fees at $0; `perplexity/*` excluded. One cap covers all three tasks, set by the 31.7 KB #14995 prompt. The worst cases are $0.0995, $0.0742 and $0.0857 ($0.259 in total). The input bound is the prompt's bytes plus 1,500 tokens. Reasoning is assumed to count within `max_tokens`, which OpenRouter documents for "most providers". The cap excludes Claude Sonnet and Opus, GPT-5.6, Gemini 3.5 Flash and GLM-5.4.
- **Extraction, application and grading:** the same procedure as round one. None of these was reached, because there was no content.

## Deviations
1. **Router.** The handoff file names `openrouter/auto` with the medium tier, but the operator instructed `openrouter/auto-code` medium, which is what ran.
2. **Price cap.** The $0.90/M prompt cap, needed to keep the longest prompt under $0.10, narrows the pool Auto Code would otherwise route to.
