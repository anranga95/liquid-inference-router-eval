# Greptile in the core matrix: what is usable, the backlog, and a policy proposal

> **2026-12-11, later:** a draft proposes replacing Greptile with a pinned Claude reviewer in a separate private repository ([CLAUDE-REVIEW-PROPOSAL.md](CLAUDE-REVIEW-PROPOSAL.md)). Not approved; nothing below changes until it is.

**Status: A, B and C adopted by the user 2026-12-11 ("Adopt A–C"), as METHODOLOGY v1.2; D (the review study) is not approved and needs its own credit figures.** C is done: blind `baseline-v2/<task>` branches for the 11 tasks, enforced in the scripts; B's labels are in [review-labels.csv](review-labels.csv). Still open: review PRs live in the study repository, whose default branch describes the study; a separate review-only repository with Greptile installed would remove that last leak, and should come before R2. Figures come from the committed records (158 first attempts, 14 blocks) and the review baselines on `origin`.

## What we have

| Standard | Blocks | Reviews | Test solves scored 5/5 | Test failures scored 5/5 | Usable for |
|---|---|---|---|---|---|
| `default-v0` (no rules file, Base, before 2026-12-11) | 11 (7 quote, 4 native) | 91 | 44 of 75 | 9 of 16 | Only as the "no rules file" condition |
| `v1` (rules file, Base or Plus per band) | 3 (xarray 4629, Astropy 14365 q03, 14369) | 27 | 18 of 18 | 8 of 9 | With the baseline caveat below |
| tests only | astropy13579-quote-01 (10 of 13 solved), xarray6992-quote-01 (0 of 13) | 0 | — | — | "not reviewed" (records carry `greptile_status`) |

The 41 backlog reviews run tonight were skipped `default-v0` PRs scored late through `request-reviews`; they are in the 91 and carry the same no-rules-file penalty.

## Issues, most serious first

1. **No review so far was blind.** Every review base on `origin` (the five `baseline-v1/` branches, the pilot's `baseline/` branches, `main`, and the `calib-01/` and `calib-02/` copies) carries the pilot's `README.md`, which reads "Liquid Inference router evaluation… compares cheapest, economy, balanced and premium", tells the reader to "compare Greptile findings against the function specification", and mentions the evaluation ledger. It also carries `.github/workflows/review-ledger.yml`, `tasks/cache.py` and `tasks/latency.py`, which have nothing to do with the task. Greptile indexes the repository, so all 118 reviews and both calibrations were made with study instructions in context. The README does not say which candidate came from which setting, so scores are still comparable within a column, but METHODOLOGY section 7 ("nothing names the venue or setting") is not met.
2. **Under `v1` the score carries almost no information.** 26 of 27 reviews were 5/5. All 7 Astropy 14365 test failures scored 5/5. So did the earlier `default-v0` failures on that task, 14 of 14 across three blocks. Calibrations 01 and 02 caught both known-bad patches, but those defects were visible in the diff. Block failures on 14365 and 14369 are different: the patch matches the issue text, and the fail-to-pass test demands behaviour the issue never states. On those tasks the reviewer judges against the issue and the tests judge against the upstream fix, so they measure different things. Where they disagree, the reviewer is arguably right about the issue and wrong about the benchmark. Tonight's xarray 6992 block (tests only) is the sharpest case: all 11 applicable patches fix the crash the issue reports (an off-protocol check with the issue's own example), yet all fail the same 12 tests and score 0. On tasks like these, tests alone under-count correct fixes, and a reviewer reading the issue is the only cheap second signal. So review is most useful on exactly the cells where tests and issue diverge, which is not what a review of every patch buys.
3. **`default-v0` scores are not comparable.** 31 of 75 test solves were docked to 4/5, nearly all for "lacks regression tests", which the frozen prompt forbids. They measure obedience to an instruction the reviewer never saw, not patch quality.
4. **Review covers least where tasks are hardest.** Only patches that apply can be reviewed: 2 of 13 on Astropy 14369. Review columns are thin exactly where a second opinion would matter.
5. **The scale is coarse and the reviewer is not pinned.** The score is a 1–5 confidence that is in practice 4 or 5. Greptile is a hosted service with no version pin, so reviews months apart may come from a different reviewer. Base reviews show no tier badge, so the tier is inferred from the date and the rules file.
6. **Cost.** $1 to $10 per review against cents of inference. Reviewing every usable patch at Base costs about 7 times the inference, and at Plus about 20 times ([REVIEW-COST.md](REVIEW-COST.md)). Tonight: 88 credits.
7. **Columns mix tiers.** Easy and medium columns are Base; hard columns are Plus. Fine within a column, but review scores are not comparable across difficulty bands.

## Proposal

**A. The core matrix is graded by tests alone.** Each cell is outcome (tests), served model and bill, as in the Q3 question. Every remaining column runs tests-only, as tonight's two did. Review becomes a small separate study with its own questions and credit figures, not a column the matrix must fill.

**B. Backlog: re-score nothing.** Keep all 118 existing reviews in their records, labelled by standard (`default-v0` or `v1`); add a `baseline_leak: true` flag to all of them and to both calibrations. Re-scoring the 91 `default-v0` reviews would cost about 91 Base credits and, judging by `v1`, return mostly 5/5. Cost: none.

**C. Fix the baselines before any further review spend (unpaid).** Rebuild `baseline-v2/<task>` with only the upstream license, the touched production files and `.greptile/config.json`, then bump METHODOLOGY to v1.2. Point `review-prs` at v2 and have it refuse a baseline holding anything else.

**D. The review study: about 10 credits for the rest of the research, bundled, each piece approved separately.**

| Step | Question | Design | Credits |
|---|---|---|---|
| R1 | Does bundling keep the reviewer's sensitivity? | Two bundles on v2 baselines, each with one known-bad patch from calibration 01 or 02 among clean solves | 2 Base |
| R2 | Did the README leak change scores? Tells us how far to trust all 118 existing reviews and both calibrations | The four calibration patches again on v2 baselines, two bundles | 2 Base |
| R3 | Does review find anything tests miss, or credit what tests wrongly fail? | After the matrix is done: one bundle per router family (4), each holding that family's test solves on the medium and hard columns plus its patches on the issue-versus-tests tasks (Astropy 14365, xarray 6992), at Base | 4 Base |
| R4, optional | Portfolio review per router setting | One PR per setting per repository holding all of that setting's applied patches (13 × 3 repositories). This is the "several commits, then one review" design | about 39 Base, only if R1 passes |

R1 to R3 total 8 credits. R4 is the only large step, and it gives every row of the matrix one reviewed judgment over its whole portfolio.

**E. Rules that stay:** a user-named credit figure per review study (already enforced in code); never reply to Greptile; scores are never edited; and where review and tests disagree, the operator writes a short note saying which is right and why.

## Decisions for the user

1. Adopt A (core matrix tests-only from now on)?
2. Adopt B (no re-scoring of the backlog)?
3. Allow C (unpaid baseline rebuild plus the METHODOLOGY v1.2 bump)?
4. Name a credit figure for R1 and R2 (4 credits) now, or leave the review study until the matrix is done?
