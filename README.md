# OpenRouter Auto Code medium: xarray round one (4629 / 3151 / 6992)

This batch is three first attempts on `openrouter/auto-code` with `cost_tier: "medium"`. Inputs come from commit `558dc09c84cb731b063171f911c452759d9123a2`. It is a two-policy batch, paired with Architect balanced.

## Results
| Task (band) | Request | Served model / provider | Generation ID | Client time | Input / output / reasoning tokens | Finish | Billed $ | Outcome | Tests | Greptile |
|---|---|---|---|---|---|---|---|---|---|---|
| 4629 (easy) | 4629-medium | deepseek-v4.1-flash-20261017 / Particle AI | gen-1796850259-muvKzdaCZVaj0m5NRrNL | 10.0 s | 4,985 / 825 / 703 | stop | 0.00099175 | **solved** | 33 / 33 | [5/5](https://github.com/anranga95/liquid-inference-router-eval/pull/39) |
| 3151 (medium) | 3151-medium | inkling-2-small-20261107 / Cloudflare | gen-1796850282-sUT9Jwy3qkXqlWvDmNVL | 40.8 s | 9,034 / 8,192 / 7,880 | length | 0.0054511 | empty response | unrun / 67 | none (empty) |
| 6992 (hard) | 6992-medium | deepseek-v4.1-flash-20261017 / Relace | gen-1796850336-8m99oQmIp2glu4IiYZOO | 31.0 s | 5,957 / 8,192 / 8,192 | length | 0.00317992 | empty response | unrun / 957 | none (empty) |

- **Spend:** $0.00962277 in total. The key's usage rose by exactly this amount, and each generation record matches its response's `usage.cost`.
- **#4629:** the patch makes `combine_attrs="override"` return a copy (`dict(variable_attrs[0])`) instead of the first object's attribute dictionary. Greptile approved it, reviewing commit `657a7c9`, which is the candidate's own commit.
- **Routing:** each response's `jev-router` stage echoes `cost_tier: auto-code` under policy `jev-code-edit-weights-20261208`, with a 19-model pool. The candidates were the same three as in the Astropy Auto Code rounds, all at `high` effort:

  | Candidate | Selection probability |
  |---|---|
  | deepseek-v4.1-flash | about 0.50 |
  | inkling-2-small | about 0.47 |
  | kimi-k3.1-pro | 0.03 |

## Controls (same grader, same image)
| Task | Baseline | Reference (production files from the upstream PR) | Manifest baseline / gold |
|---|---|---|---|
| 4629 | 32/33 | 33/33 | 32 / 33 |
| 3151 | 66/67 | 67/67 | 66 / 67 |
| 6992 | 945/957 | 957/957 | 945 / 957 |

## Method
- **Prompts:** `prompt.txt` read as UTF-8 and sent as one user message. Before dispatch, the script asserted the message's SHA-256 against the handoff hash, which equals the Architect balanced `prompt_sha256`. Base and test hashes match Architect's rows too.
- **Request:** `max_tokens` 8,192, a fresh `session_id`, no tools and no retries. The provider filter is `provider.max_price` with prompt ≤ $0.90/M and completion ≤ $8.50/M; request, image and audio fees at $0; `perplexity/*` excluded. These are the same filters as the Astropy Auto Code rounds. The worst cases are $0.0854, $0.0998 and $0.0940 ($0.279 in total). The input bound is the prompt's bytes plus 1,500 tokens. Reasoning is assumed to count within `max_tokens`, which OpenRouter documents for "most providers".
- **Grading:** the first complete fenced diff block is extracted. It must touch only `xarray/` production paths and apply with `git apply --recount`. Grading uses the pinned `linux/amd64` image with `--network none`. Inside it, the base is reset, the candidate applied with `git apply --recount`, then `test.patch`, the `testbed` environment activated, and `python -m pytest -rA --tb=short -q` run with every required ID as a separate argument. A solve requires exit code 0 and every required ID passing.
- **Review:** a blind PR against `openrouter/xarray-round1/baseline-4629`. That baseline holds the pinned `xarray/core/merge.py` and the license, byte-identical to Architect's review baseline. The PR text is identical to Architect's PR #36. The PR is closed after capture, and its branch is kept.

No deviations from the handoff.
