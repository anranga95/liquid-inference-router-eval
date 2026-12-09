# pytest crossover on OpenRouter Auto Code low and medium

Run six independent first attempts: each task once at low and once at medium on `openrouter/auto-code`. Use `max_tokens=8192` and enforce a maximum of $0.10 per call ($0.60 total). Use the same provider price bounds across tiers for each task, preflight against the input size and output limit, and record any blocked cells. Record requested and echoed tier, model, provider, routing metadata, wall time, billed cost, token usage and finish reason. Flag unconfirmed tiers explicitly.

| Frozen instance | Difficulty | Required tests | Prompt SHA-256 |
|---|---|---:|---|
| [7205](https://github.com/anranga95/liquid-inference-router-eval/tree/c49b4fc1f49f145da1be9b8f4a80a8eb9fc5026b/manifests/pytest/7205) | easy | 26 | `b7663a05cf0f75659e5b52906868aee1fe5e5687d2d31cff4f279dfa06bb1718` |
| [10051](https://github.com/anranga95/liquid-inference-router-eval/tree/c49b4fc1f49f145da1be9b8f4a80a8eb9fc5026b/manifests/pytest/10051) | medium | 16 | `e01bf966fb9336b887732d575ff4d8b940583fefc9739952a2b722f9011557fc` |
| [5631](https://github.com/anranga95/liquid-inference-router-eval/tree/c49b4fc1f49f145da1be9b8f4a80a8eb9fc5026b/manifests/pytest/5631) | medium | 16 | `1e46bd80abd1202112cf71fe45db1fa67c2c1b161117e4f5094b7f5a8774740d` |

Use commit `c49b4fc1f49f145da1be9b8f4a80a8eb9fc5026b`. For each task send the corresponding `prompt.txt` blob as one UTF-8 user message. Preserve LF and the final newline and verify SHA-256 before dispatch. Use fresh contexts, no tools, no reference patch, no grader inputs and no other candidate outputs.

Use the base from the sibling difficulty-sample.json manifest and the linux/amd64 image in grader-image.txt. Extract the first complete fenced diff and apply with git apply --recount to the original base. Apply the frozen test.patch, activate the testbed environment, then run python -m pytest -q -rA --tb=short with every required-tests.json node ID as a separate argument, network disabled. Require exit zero and all listed tests passing. If empty or unusable, log tests unrun. Preserve first attempts without retries.

Open blind PRs for applicable patches and verify each Greptile score against the reviewed commit. Publish receipts on openrouter/pytest-round1/results and normalized rows as auto-code-low and auto-code-medium in results/openrouter/pytest-<id>.csv on results/december-pilot. Update your cells in SWE-TASKS.md and rebuild the dashboard. Stop after the six requests.
