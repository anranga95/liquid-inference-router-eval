# xarray crossover on OpenRouter Auto Code medium

Run exactly one first attempt on each of these three SWE-bench Verified instances. Use `openrouter/auto-code` at medium with 8,192 output tokens and a maximum charge of $0.10 per request ($0.30 total). Use the same price-bound preflight as the prior Auto Code batch, record the provider filters, and log a blocked request if the cap cannot be guaranteed.

| Task | Band | Required tests | SHA-256 of the user message |
|---|---|---:|---|
| [pydata__xarray-4629](https://github.com/anranga95/liquid-inference-router-eval/tree/558dc09c84cb731b063171f911c452759d9123a2/manifests/xarray/4629) | easy | 33 | `f3ba96a347d4c2bdc39d1b7839839cee342661989c90521f71ca500ca0de5777` |
| [pydata__xarray-3151](https://github.com/anranga95/liquid-inference-router-eval/tree/558dc09c84cb731b063171f911c452759d9123a2/manifests/xarray/3151) | medium | 67 | `cd4e89504ba203b4e47b863531e64db2f270defb9f06527d8b73a89d9f3402f0` |
| [pydata__xarray-6992](https://github.com/anranga95/liquid-inference-router-eval/tree/558dc09c84cb731b063171f911c452759d9123a2/manifests/xarray/6992) | hard | 957 | `6b6dee0c029880194caa366add9684c4c21d180290f68ec1092eeab028471b9e` |

Read the Git blob `558dc09c84cb731b063171f911c452759d9123a2:manifests/xarray/<number>/prompt.txt` as UTF-8, preserving LF and the final newline. Send it as a single user message. Verify the message hash before dispatch. The files contain the exact source context Architect received. Withhold grader inputs, the reference fix, other submissions and reviews. Use a fresh context per task with no tool calls or paid retries.

The [manifest](https://github.com/anranga95/liquid-inference-router-eval/blob/558dc09c84cb731b063171f911c452759d9123a2/manifests/difficulty-sample.json) pins each base commit. Use the task's recorded grader image digest on linux/amd64 with networking disabled. Extract the first complete fenced diff, apply it to the base with `git apply --recount`, apply `test.patch`, activate the testbed environment and run pytest on every node ID in `required-tests.json` as a separate argument. A solve requires exit zero and the full required count. Preserve the raw response, empty or truncated outputs, and test failures. Report tests as unrun when no patch applies.

Open blind evaluation PRs for applicable patches. Record the exact reviewed SHA and Greptile score. Publish receipts and grades on `openrouter/xarray-round1/results`; include request ID, selected provider and model, request settings, prompt and grader hashes, tokens, finish reason, billed USD, latency and PR link. Add normalized `auto-code-medium` rows under `results/openrouter/` on `results/december-pilot`, update the OpenRouter cells in `SWE-TASKS.md` on main and rebuild the dashboard. Preserve the Architect rows. Stop after these three first attempts.
