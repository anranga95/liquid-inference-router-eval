# Three OpenRouter medium attempts

Run one fresh openrouter/auto request with the native medium cost tier per row. Claim these OpenRouter cells on main before dispatch.

| Instance | Task | Difficulty |
|---|---|---|
| astropy__astropy-14995 | NDData mask propagation | Easy |
| astropy__astropy-14182 | Header rows in reStructuredText tables | Medium |
| astropy__astropy-13579 | World-to-pixel conversion in sliced WCS | Hard |

Use [these frozen inputs](https://github.com/anranga95/liquid-inference-router-eval/tree/128730bf30983d53d916096b5b17a757032e46a9/manifests/astropy) and the base and context_file entries in [the manifest at the same commit](https://github.com/anranga95/liquid-inference-router-eval/blob/128730bf30983d53d916096b5b17a757032e46a9/manifests/difficulty-sample.json). The prompt is the verbatim UTF-8 prompt.txt for that instance in a single user message. Use the LF bytes in this corrected commit. Before dispatch, assert that SHA-256 of the decoded user message encoded back to UTF-8 equals the matching Architect balanced prompt_sha256 in results/requests.csv. The earlier freeze at 0a67bfeb contained mixed line endings. Withhold the tests and reference fix. Use 8,192 output tokens and verify enforcement of $0.10 maximum per request for the actual input length, $0.30 overall. Report a blocked preflight if the bound cannot be enforced. Stop after the three first attempts.

Use the prior Astropy patch extraction, git apply --recount and network-isolated grading procedure. Use each instance's pinned base, grader-image.txt, test.patch and all IDs in required-tests.json. Required totals are 180, 10 and 41 respectively. Blind-review applicable patches in the evaluation repo and verify the reviewed commit. Preserve empty responses, rejected patches and failures. Record request ID, base/prompt/test hashes, selected provider/model, billed cost, client wall time, finish reason, token usage, tests passed/required, PR URL, SHA and Greptile score.

Publish receipts on openrouter/astropy-round2/results, update the OpenRouter columns in SWE-TASKS.md and add normalized medium rows under results/openrouter/ on results/december-pilot. Rebuild using scripts/render_log.py. This is a two-policy batch; the four-policy scoreboard excludes these tasks. Return the task-level records and links; defer comparative analysis.
