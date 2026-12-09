# Liquid Inference router evaluation

The December pilot compares cheapest, economy, balanced and premium on the same two Python tasks. Each policy receives the base file and its specification once, with the same output limit and request cap. A solve requires all held-out checks for that task to pass. Cost per solve divides the cost of all attempts for a route by its solves. A route with zero solves has no defined cost per solve.

Each candidate pull request targets the same main-branch baseline. The title and branch identify the task and an opaque candidate ID. Preserve the first submitted patch. Compare Greptile findings against the function specification and a reproducible failing case before counting a defect. Record whether the review ran and whether it found a correctness or maintainability issue. The local evaluation ledger retains the mapping to route, model and settled charge.

The December receipt probe measured routing decisions independently of this coding pilot. Across 72 coding-labeled calls to the default, economy, balanced and premium policies, all 72 fell back to the general intelligence index.

## Experiment handoff

The request-level dataset is on the results/december-pilot branch in results/requests.csv. Each row records the base revision, test digest, requested policy, served model, buyer cap, settled cost, client elapsed seconds, token usage, test result, reviewed revision, confidence and finding links. These first two tasks are controlled Python fixtures. For the next repository batch, record the upstream repository, pinned base, issue URL and regression test command before submitting candidates. Claude can prepare independent task manifests and reproduce the baseline failure while the runner handles routing and billing.

Import the complete set of local run directories with scripts/import_receipts.py RUN [RUN ...] results/receipts.csv. Use unique candidate IDs. The collector joins the blinded PRs and generates results/repair-queue.json. GitHub Actions records scores and findings before closing scored experiment PRs. The source commits and review links remain available.

For a queued repair, fetch the candidate branches and run python3 scripts/prepare_repair.py PARENT_REQUEST_ID. This prepares the specification, original patch, exact review feedback and required served model. Each funded repair gets a fresh candidate branch and request ID. Link the parent ID, verify the served model against the parent, re-run the same checks and request a fresh blind review. Track the initial attempt and cumulative spend through repair separately. Automatic paid repair dispatch is pending. Fixed-model DeepSeek benchmark runs are retired from this study.
