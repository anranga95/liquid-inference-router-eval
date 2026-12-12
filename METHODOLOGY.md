# Methodology: what does it cost to get a correct result?

**Version 1.2, 2026-12-11.** This is the protocol every session follows when it adds to the results, so that every cell of the matrix is comparable. [RUNBOOK.md](RUNBOOK.md) says how to run the commands; this file says what must stay fixed. Changing anything here needs the user's approval, a version bump and a line in the change log at the end.

## 1. The matrix

The result is one matrix: **did the routed model solve the task, and what did it cost?**

- **Rows: the 13 router settings.** Architect cheapest, economy, balanced and premium; OpenRouter Auto Code low, medium and high; Jev Router low, medium and high; Pareto Code low, medium and high. Their request shapes are fixed in `ROUTERS` in [scripts/openrouter_block.py](scripts/openrouter_block.py).
- **Columns: one block.** A block sends one frozen task to every router setting in one dispatch window. Two blocks on the same task are two columns (replicates), never one.
- **A cell is one first attempt.** One request, no retry, no repair.

Every cell shows its outcome, the model that was served and the bill. **The tests alone decide the outcome; the core matrix needs no review** (section 7). The outcome is one of these, and nothing else:

| Outcome | Meaning |
|---|---|
| **Solved** | The extracted patch applies and every required test passes (grader exit 0) |
| **Failed x/y** | The patch applies; x of y required tests pass |
| **No usable patch** | No first fenced diff, a malformed one, or one that touches non-production paths |
| **Empty response** | HTTP 200 with no message content |
| **Timeout** | HTTP 524 (Architect's ~125 s front-end limit); charge unknown |
| **HTTP 503 overloaded** (or another HTTP status) | No usable body; charge unknown unless a receipt exists |
| **Response lost** | The client got no body; charge from the venue's own record if there is one |
| **Not run** | The cell was not dispatched in this column |

**A reviewed solve** is a Solved cell whose Greptile review scored 5/5 under the review standard of section 7. It is a second layer on top of the matrix, not part of "Solved". From v1.2 blocks run tests-only by default (`review.reviewed: false`), and review is a separate study with its own questions and credit figures (section 7).

## 2. Apples to apples

Every cell in one column shares all of these, and each is recorded in `run.json` and in each record:

- the prompt bytes (`prompt_sha256`), the base commit, the required tests and test patch (`tests_sha256`) and the grader image digest;
- the dispatch window: every router starts at T + 60 s after the block's quote capture;
- the extraction rule (section 5) and the outcome vocabulary (section 1);
- whether the column was reviewed, and if so the review rules file (its SHA-256), the tier and the blind baseline.

Across columns, everything above is the same except the task-specific files, and the review tier may differ by difficulty band (section 7), always recorded.

**An empty cell is filled by running a new block, never by adding a cell to an old column.** Router pools and prices change from day to day, so a cell dispatched later is not comparable with its neighbours. Inference costs cents per block; a full block on all venues is the default way to fill gaps.

## 3. Tasks

- **Selection.** Tasks come from a pre-registered draw: the rule, seed and order are written down before any output is seen ([the 2026-12-10 draw](manifests/blocks/pytest15439-quote-01/selection.json), exhausted on 2026-12-11; [status](manifests/draw/2026-12-10-draw-status.json)). A new draw needs the user's approval before it is used. Replicates of accepted tasks need no draw. The earlier pilot columns (xarray 4629, Astropy 14365, Astropy 14369) came from a stratified SWE-bench Verified sample ([difficulty-sample.json](manifests/difficulty-sample.json)).
- **Acceptance checks.** (a) The issue contains no code diff of the fix. (b) The added tests check only behaviour the issue describes (the SWE-bench Verified criterion; a fix written only for the issue must be able to pass them). (c) In the pinned grader, the fail-to-pass tests fail on the base and pass with the upstream fix, identically across three runs each.
- **Difficulty band**, set before dispatch, on one scale: estimated expert repair time **easy** under 15 min, **medium** 15 min to 1 h, **hard** 1 to 4 h. Use SWE-bench Verified's annotation when the task is in that dataset; otherwise the operator's estimate, with a one-line reason in the block README.
- **Freezing** (exact recipe in the RUNBOOK and earlier block READMEs):
  - prompt = issue title, issue body, the fixed instruction, then the full production file(s): `title\nbody\n\n\nReturn one unified diff against the pinned checkout in a fenced diff block. Only modify production code.\n\nFile <path>\n<content>`;
  - required tests = the whole touched test file at the outer test level, fail-to-pass first, xfails excluded;
  - grader = a Dockerfile pinned by image digest, run with `--network none`; base and upstream fix each scored three times, identical results required;
  - `grader-spec.json` holds the hashes; a blind `baseline-v2/<task>` branch holds the license, the production files at the base commit and the review rules file (section 7). Older `baseline/<task>` and `baseline-v1/<task>` branches are never changed, because old review PRs target them.

## 4. Dispatch

- **Spending.** No paid request without a figure the user named for that block, recorded word for word with the time in `approval.source`. An approval covers one block. Sessions and sub-agents never approve spending.
- **One request per arm.** No retries, repairs, output limits, reasoning hints, or price or provider filters. Architect gets a per-arm buyer cap; that is its only guard.
- **Quote capture** at T (and an extra-panel capture at T − 310 s if listed), dispatch at T + 60 s. The collector allows one capture per five minutes across all experiments, so blocks start at least six minutes apart, whoever runs them.

## 5. Extraction and grading

- **Extraction:** the first fenced diff block in the message content, production paths only, applied with `git apply --recount` to the baseline. No repair, no second diff, no reasoning text. Anything else is "No usable patch".
- **Grading:** the task's frozen `grade_docker.sh` in the frozen image, no network. Solved means exit 0 and every required test passing.

## 6. Cost accounting

- **Inference bill per cell:** Architect's exchange receipt, or OpenRouter's generation record. A charge with no receipt is **unknown**, never zero; any ratio that includes one is unresolved. For each block, the rise in OpenRouter account usage must equal the sum of the OpenRouter arms' bills (the key is shared, so the bills, not the balance, are the spend).
- **Test cost:** local Docker compute; record wall time, no dollar figure.
- **Review cost per block:** Greptile credits used × $1 per credit (Pro plan; Base 1, Plus 3, Apex 10 credits per review). Recorded per block next to the inference spend, because review costs far more than inference (see [the review-cost analysis](results/phase2/analysis/REVIEW-COST.md)).

## 7. Review standard (Greptile)

- **Rules file.** `.greptile/config.json` on every `baseline-v2/<task>` branch (made by `block_pipeline.py rules-baseline`), so it sits on both sides of each review PR and is never in a candidate's diff. Copy it byte for byte from [manifests/review/rules/](manifests/review/rules/) (`base.json` or `plus.json`): patches are production-only by design, so the reviewer must not ask for tests or lower the score for them, and judges correctness, regressions and edge cases. Only the `effort` value differs between the files. Record the tier as `review.tier` and the file's SHA-256 as `review.config_sha256` in `run.json`; `block_pipeline.py review-prs` refuses to open PRs unless the baseline's copy matches.
- **Tier, fixed per column, never `auto`.** The `effort` key in the rules file sets it. Plus and Apex reviews show it in the footer ("Review tier: plus"); Base reviews show no badge, so a scored review without one is recorded as `base`. Records store it as `greptile_tier`. Bands: **easy and medium tasks at Base; hard tasks at Plus; Apex only after its own calibration**, which the first hard block provides. (Section 10 records the calibration behind this.)
- **What is reviewed:** by default nothing: the core matrix is graded by tests alone. Review runs only as a review study the user has approved credits for (section 8), each with a stated question ([REVIEW-POLICY.md](results/phase2/analysis/REVIEW-POLICY.md)). When a block is reviewed, every applicable patch is reviewed, test failures included, so reviewer-versus-tests agreement stays measurable; one review per PR. A block may run with no review: its cells are graded by the tests alone and their Greptile column reads "not reviewed". Whether a column was reviewed is part of what must match within it.
- **Blind.** Same title pattern, body (the problem statement) and commit message for every candidate; branch names are random (`review/cand-<hex>`). Nothing names the venue or setting. **The review base is `baseline-v2/<task>`**: one parentless commit holding only the upstream license, the task's production files and `.greptile/config.json` (`block_pipeline.py rules-baseline` or `blind-baseline`). `review-prs` and `greptile_calib.py open` refuse any base holding another file. Older bases (`main`, `baseline/<task>`, `baseline-v1/<task>`, `calib-01/02`) carried the pilot README naming the router study and are never used for new reviews. **Known remaining leak:** review PRs live in the study repository, whose default branch describes the study; only a separate review repository removes that (the user's decision).
- **Never reply to a Greptile comment** and never react to its findings: it learns from replies, which would change the reviewer between blocks. Re-request only a review Greptile skipped (`block_pipeline.py request-reviews`), never a scored one.
- **Disagreements.** The tests decide "Solved". When review and tests disagree (a test solve below 5/5, or a test failure at 5/5), the operator reads the diff and writes a short note in the block README: which is right and why. Scores are never edited.
- **Changing the rules text or a tier band** needs a calibration on at least two known-bad patches (they fail tests) and two known-good ones, recorded under `manifests/review/greptile-calib-<nn>/`, and a version bump here.
- **Existing reviews are kept, never re-scored by default** (user decision, 2026-12-11). [review-labels.csv](results/phase2/analysis/review-labels.csv) (`scripts/review_labels.py`) labels every score: `default-v0` (no rules file, before 2026-12-11), `v1` (rules file) or a calibration, and `baseline_leak: true` for all of them. None is comparable with v1.2 reviews: `default-v0` never (it penalises the missing tests the prompt forbids), and the leaked `v1` and calibration scores only once a re-review on blind baselines shows the leak made no difference.

## 8. Working in parallel

- **One owner per block.** A block ID is used once. Before starting, `git fetch`, check that `manifests/blocks/<id>/` does not exist on `results/december-pilot`, and leave six minutes after any other capture.
- **Own worktree or branch per session.** Push to `results/december-pilot` only as a fast-forward (`git merge-base --is-ancestor origin/results/december-pilot HEAD` first); on a conflict, fetch and rebase, never force.
- **Shared files** (this file, RUNBOOK.md, AGENTS.md, `scripts/`) change in one session at a time, as their own commit. Changes to this file need the user's approval.
- **Greptile budget: the user names a credit figure for every review.** The delegation of 2026-12-11 ("use Greptile as needed") was withdrawn the same night, after 88 credits in one evening: "Greptile is starting to get expensive... we need to cool it". Reviews are now approved like inference: the proposal gives the number of PRs, the tier and the credits (Base 1, Plus 3, Apex 10), and the user's figure is recorded as `review.approval` (`{"credits": N, "source": "..."}`) in `run.json`, or as `approval.json` in a calibration directory. `review-prs`, `request-reviews` and `greptile_calib.py open` refuse without it or past it. Agents never approve review credits for themselves or each other.

## 9. Reporting a block

A table with one row per cell: router, setting, model served, bill, outcome, and Greptile score and tier, or "not reviewed" for a tests-only block. Then the spend: inference known plus unknowns (with their caps), the OpenRouter reconciliation, review credits; then short observations, including any review-versus-tests disagreement.

## 10. Change log and calibration record

- **v1.2, 2026-12-11.** Adopted by the user ("Adopt A–C"): (A) the core matrix is graded by tests alone and blocks run tests-only by default; (B) no existing review is re-scored, all are labelled in `review-labels.csv`; (C) reviews use blind `baseline-v2/<task>` branches only, enforced in `review-prs` and `greptile_calib.py`. Built for the 11 tasks with blocks under this protocol. Sections 1, 2 and 7.
- **v1.1, 2026-12-11.** Greptile reviews need a user-named credit figure per block or calibration, enforced in the scripts; a block may run tests-only (sections 7 and 8).
- **v1, 2026-12-11.** First written version, consolidating the rules used since 2026-12-10. Review standard set from Greptile calibrations [01](manifests/review/greptile-calib-01/README.md) (Plus) and [02](manifests/review/greptile-calib-02/README.md) (Base): the same four patches, two that fail tests and two clean test solves that the default setup docked for missing tests.
