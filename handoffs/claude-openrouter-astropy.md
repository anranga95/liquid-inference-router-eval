# OpenRouter Astropy crossover

Run six first attempts on OpenRouter: low and medium on each of the three Astropy instances. Codex already ran the Architect arm. Work in a separate clone of anranga95/liquid-inference-router-eval. Claim the OpenRouter cells in SWE-TASKS.md on main. Use openrouter/astropy/* for experiment and blind candidate branches. Publish PRs only to our evaluation repo.

## Freeze before spending

Use inputs from commit `98ec1eece63c0f653d7734cfb3cf5b48fb2f3b89` on results/december-pilot. The manifest is manifests/difficulty-sample.json. Instance numbers 14309, 12907 and 13398 correspond to easy, medium and hard. Under manifests/astropy/<number>/ you will find prompt.txt, test.patch, required-tests.json and grader-image.txt. Match the base SHA, prompt SHA-256 and test.patch SHA-256 against the original Architect economy/balanced rows in results/requests.csv. Give each model exactly one user message containing the UTF-8 prompt.txt bytes, including trailing whitespace. Keep the test overlay, test IDs, upstream fix, reviews and other candidates out of model context.

## Dispatch and meter

Use openrouter/auto with the documented auto-router plugin cost_tier low or medium. Verify current support and record the submitted plugin settings, any pool restrictions and whether tier acceptance is confirmed. Six independent single-turn calls, max_tokens 8192, at most $0.10 each and $0.60 combined. Reuse the verified budget-control approach from the prior crossover and recompute the worst-case input, output, reasoning and fee exposure for each actual prompt. If a call cannot fit the ceiling, report it as blocked before spending. A blocked or unbilled preflight is not an observed routing failure. Keep first responses, including empty or malformed ones. No paid retries or repairs.

## Apply and grade

Use the first fenced diff block matched by the Architect extractor (Python regular expression `^\x60\x60\x60diff\s*\n(.*?)^\s*\x60\x60\x60` with DOTALL and MULTILINE). Strip outer newlines from the captured diff and append one LF. Reproduce the original applicability check using the base production files in the prompt: easy uses the full pinned astropy/io/fits/connect.py, medium uses astropy/modeling/separable.py, hard uses astropy/coordinates/builtin_frames/{itrs.py,intermediate_rotation_transforms.py,__init__.py}. Restrict changes to Astropy production code. Run git apply --recount against the pinned files and preserve the first-attempt outcome. A failed apply or empty response has zero solves and no Greptile score.

For an applicable diff, use the supplied linux/amd64 image digest, disable networking, reset /testbed to the manifest base, apply the candidate with git apply --recount, then apply test.patch. Activate the testbed conda environment, set OPENBLAS_NUM_THREADS=1, and execute python -m pytest -rA --tb=short -q with every ID from required-tests.json as a separate argument. Compare explicit PASSED IDs to the entire required set, stripping ANSI colors from logs. Required totals are 142, 15 and 72. Run the same baseline and reference controls; Architect's reference passed 142/142, 15/15 and 71/72. The hard reference failed the refraction test in IERS time interpolation. Keep that test in the denominator and disclose any control mismatch.

## Review and publish

Open one blind PR per applicable candidate against its task baseline, score the original commit, record Greptile confidence and finding URLs, and archive it after capture. Keep original generation IDs and reconciled billed amounts, router/tier, served model, provider, client wall time, tokens, finish reason, prompt/test/base hashes, budget, required/passed tests, solve flag, PR URL and reviewed SHA. Preserve empty responses and failures in cost per solve. Missing reviews stay blank.

1. Publish a sanitized full ledger on openrouter/astropy/results.
2. Update all three OpenRouter cells in SWE-TASKS.md on main with **low and medium cost, solve outcome, tests passed, Greptile score or reason absent, and PR or receipt links**. Preserve Codex's columns. Mark a batch complete after both outcomes and any applicable reviews are recorded.
3. On results/december-pilot, add one CSV per task under results/openrouter/ using exactly the headers in 1308.csv. Use task IDs astropy__astropy-14309, astropy__astropy-12907 and astropy__astropy-13398, plus immutable links to your full ledger. Read dashboard/README.md, run python3 scripts/render_log.py and commit the inputs and both generated HTML files. Verify the public scoreboard expands from two to five shared tasks and that the six new OpenRouter rows appear in matched receipts. Partial or blocked batches should leave the corresponding tasks outside the paired cohort.
4. Return the three task comparisons and the public links. Report any scoring, spending or comparability exceptions.
