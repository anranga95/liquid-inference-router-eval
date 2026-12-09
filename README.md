# Liquid Inference router evaluation

[Inference performance dashboard](https://anranga95.github.io/liquid-inference-router-eval/) · [Phase 2 protocol and agent assignments](PHASE-2.md) · [Task tracker](SWE-TASKS.md)

## Archived December study

[Open the public experiment log](https://anranga95.github.io/liquid-inference-router-eval/archive.html) to compare router choices, grades and cost per solve. Each Astropy task links to its SWE-bench statement, upstream issue, upstream fix and available candidate diffs.

[SWE crossover tracker](SWE-TASKS.md) records task ownership, solve outcomes and Greptile reviews for the Codex and Claude arms.

The December pilot compares cheapest, economy, balanced and premium on the same two Python tasks. Each policy receives the base file and its specification once, with the same output limit and request cap. A solve requires all held-out checks for that task to pass. Cost per solve divides the cost of all attempts for a route by its solves. A route with zero solves has no defined cost per solve.

Each candidate pull request targets the same main-branch baseline. The title and branch identify the task and an opaque candidate ID. Preserve the first submitted patch. Compare Greptile findings against the function specification and a reproducible failing case before counting a defect. Record whether the review ran and whether it found a correctness or maintainability issue. The local evaluation ledger retains the mapping to route, model and settled charge.

The December receipt probe measured routing decisions independently of this coding pilot. Across 72 coding-labeled calls to the default, economy, balanced and premium policies, all 72 fell back to the general intelligence index.
