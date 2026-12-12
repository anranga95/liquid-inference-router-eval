# Proposal: Claude replaces Greptile as the study's reviewer

**Status: draft, 2026-12-11. Not approved.** The user and Codex review it. Only the user can approve. Nothing here has been set up, and no review has been run. METHODOLOGY.md is unchanged until approval. The draft files are [review.yml](../../../manifests/review/claude/review.yml) (the workflow) and [verdict.schema.json](../../../manifests/review/claude/verdict.schema.json) (the verdict format).

## Why switch

- **Cost.** Greptile charges $1 (Base) to $10 (Apex) per review, from 7 to 20 times the inference cost of a block ([REVIEW-COST.md](REVIEW-COST.md)). The user's Claude subscription covers reviews run through the Claude GitHub Action at no per-review charge.
- **The reviewer can be pinned.** Greptile is a hosted service with no version pin. Claude can be pinned at three points: the Action at a commit, the model ID, and a hashed workflow file that holds the prompt, the tools and the output schema.
- **No learning between reviews.** Greptile learns from replies, which is why we never reply to it. The Action is stateless: each review starts with an empty context.
- **A defined verdict instead of a coarse score.** Greptile's score is a 1–5 confidence that in practice is 4 or 5: 26 of 27 v1 reviews were 5/5 ([REVIEW-POLICY.md](REVIEW-POLICY.md), issue 2). Claude returns schema-checked JSON. From it we compute a pass/fail verdict by a fixed rule and keep every finding.
- **One reviewer for every difficulty band.** Greptile used Base on easy and medium tasks and Plus on hard ones, so its scores could not be compared across bands. Claude uses the same model and prompt everywhere.

## Options considered

| Option | Rejected or chosen, and why |
|---|---|
| Managed Claude Code Review (GitHub app, `@claude review`) | **Rejected.** Team and Enterprise plans only. It is billed as usage credits separate from the plan. Anthropic picks the model, so it can't be pinned. It gives no score or verdict schema. ([docs](https://code.claude.com/docs/en/code-review.md), [costs](https://code.claude.com/docs/en/code-review-costs.md)) |
| `/code-review --comment` run from an operator's Claude Code session | **Rejected.** The session holds the whole study (AGENTS.md, records, router names), so the review is not blind. |
| **Claude GitHub Action (`anthropics/claude-code-action`) in a separate private repository, signed in with a subscription token** | **Chosen.** It uses the plan, not API billing ([docs](https://code.claude.com/docs/en/github-actions.md)). It runs on a clean runner with no memory and no study files. The model, tools and output schema can all be pinned. |

## Design

### 1. A separate, private review repository

The separate repository is the decision already open in REVIEW-POLICY.md. This switch makes it close to required: the Action loads `CLAUDE.md` from the checkout, and the study repository's `main` describes the study.

- It has a neutral name, for example `patch-review-01`, and is private.
- **Its default branch holds one file: `.github/workflows/review.yml`.** It has no README, no CLAUDE.md, and nothing that names a router, a venue or the study.
- **Each task gets one base branch, `base-<8 hex>`.** It is a parentless commit with only the upstream license and the task's production files at the base commit. It is the same tree as `baseline-v2/<task>` minus `.greptile/config.json`. The `<8 hex>` is random and recorded in `run.json`, so the branch name does not name the task's repository.
- **Candidate PRs** use random branch names (`cand-<hex>`) and the same title pattern, body (the problem statement) and commit message for every candidate, as in v1.2.
- **No `pull_request` trigger.** The workflow runs only when the study script dispatches it with a PR number. Nothing reviews on push or on opening a PR, so the number of reviews is exactly the number the script dispatches, and the script refuses to dispatch past the approved count.

### 2. The pinned reviewer

| Pinned item | Value | Recorded in `run.json` as |
|---|---|---|
| Action | `anthropics/claude-code-action` at a full commit SHA, fixed at setup | `review.action_sha` |
| Model | `claude-opus-5-5` (`--model`) | `review.model` |
| Prompt, tools, turn limit, output schema | All in `review.yml`; tools limited to `Read, Grep, Glob`; no shell, no code run, no network tools | `review.workflow_sha256` |
| Claude Code version | Read from each run's execution log | Per record: `review_cli_version` |

**The prompt says what the Greptile rules file said, and does not name the study.** The change is production-only by design, so the reviewer must not ask for tests. It judges whether the change fixes the bug in the body, and whether it introduces regressions, edge-case or compatibility problems. The PR title, body and diff are written to the runner's temp directory, outside the checkout. The prompt points to them there.

**Any edit to `review.yml` makes a new reviewer.** This includes a newer Action or a different model. A new reviewer needs a calibration (section 4) and a version bump.

### 3. The verdict

The Action returns schema-checked JSON ([verdict.schema.json](../../../manifests/review/claude/verdict.schema.json)):

- `fixes_issue`, true or false;
- a list of `findings`, each marked `important` or `nit`, with a file, an optional line and a summary.

The model does not give the verdict. We compute it:

- **pass:** `fixes_issue` is true and there are no `important` findings;
- **fail:** anything else;
- **no verdict:** the run produced no valid JSON. This is recorded as `review_status: "no verdict"`. It is never retried, in the same way as a timeout in a matrix cell.

**A reviewed solve** is a Solved cell (tests) whose review is **pass**. The tests still decide "Solved". The review stays a separate layer, and the core matrix stays tests-only.

The workflow posts the JSON as one PR comment and keeps it, with the run log, as a 90-day artifact. The study script collects it from the comment and writes these fields to each record:

- `review_status`, `review_verdict`, `review_fixes_issue`;
- `review_important`, `review_nits`;
- `review_run_url`;
- the run's token counts and Claude Code's own cost estimate, as `review_usage`.

### 4. Calibration before any block review (`claude-calib-01`)

- **The patches.** The same four patches as Greptile calibrations [01](../../../manifests/review/greptile-calib-01/README.md) and [02](../../../manifests/review/greptile-calib-02/README.md): two the tests catch (pytest 15571 Architect cheapest, 211/213; xarray 11947 Architect balanced, 246/250) and two clean test solves (xarray 11947 Auto Code medium; Astropy 20969 Auto Code medium).
- **Each patch is reviewed twice.** That gives eight reviews. Claude reviews are not documented as deterministic, so the second run measures how far the same patch can come out differently.
- **One plumbing check first.** A PR that changes one comment line, to confirm dispatch, the schema and collection end to end. Its verdict is not used.
- **It passes if:** both caught patches **fail** on both runs, with the defect the tests show named among the important findings; both clean patches **pass** on both runs. Anything else is reported and the reviewer is not used until the user decides.
- **Records** go under `manifests/review/claude-calib-01/`, in the same layout as the Greptile calibrations.

That is **9 reviews** of plan usage. The run logs give tokens per review, which sets the expected cost of later review studies.

### 5. Approval and usage accounting

- **Reviews cost no money but use the plan.** Every review study still needs a figure the user names, now a number of reviews: `review.approval: {"reviews": N, "source": "..."}`. The scripts refuse without it or past it. Agents never approve reviews for themselves or each other. This replaces the credit figure in METHODOLOGY section 8.
- **What is recorded per block:**
  - review count;
  - total tokens;
  - Claude Code's cost estimate, labelled "plan usage, not billed";
  - GitHub Actions minutes.
  Section 6 "Review cost" changes from Greptile credits to these.
- **Plan usage is shared.** Reviews draw on the same plan limits as the user's own Claude use. A large batch may hit a limit mid-run. If that happens, the remaining PRs stay "not reviewed" and are dispatched later. They are not retried. A review that started and failed is "no verdict".

### 6. What happens to Greptile

- **No new Greptile reviews.** The Greptile app can be removed from the study repository; the user does this.
- **Old scores are unchanged:** all 126 Greptile scores (118 block reviews and the 8 calibration reviews) keep their labels in [review-labels.csv](review-labels.csv) (`baseline_leak: true`). They are never mixed with Claude verdicts. In records and on the matrix page, Greptile fields keep their names (`greptile_*`) and Claude fields are new (`review_*`).
- **METHODOLOGY section 7 keeps its Greptile text** under a heading "Greptile (until v1.3, historical)", so the old scores can still be read.
- **The review study (REVIEW-POLICY.md, D) is reshaped.**
  - R1 (does bundling keep sensitivity?) is dropped: there is no per-review price left to save by bundling.
  - R2 (did the README leak change Greptile's scores?) becomes optional. It would need Greptile again.
  - R3 (does review find what tests miss, or credit what tests wrongly fail?) remains the main question. It is the best use: the issue-versus-tests tasks (Astropy 14365, xarray 6992), where all 11 applicable xarray patches fix the crash but fail the same 12 tests.
  - Each R step is proposed later with its own review count.

## Changes to METHODOLOGY (v1.3, on approval)

1. **Section 1:** "A reviewed solve" becomes a Solved cell whose Claude review verdict is pass (section 7).
2. **Section 6:** review cost is reviews, tokens, Claude Code's cost estimate (plan usage, not billed) and Actions minutes, instead of Greptile credits.
3. **Section 7, rewritten as "Review standard (Claude)":**
   - the separate review repository and its blind base branches;
   - the pinned workflow (Action SHA, model, `workflow_sha256`);
   - dispatch-only reviews, one per PR, never retried;
   - the verdict rule;
   - calibration before first use, and after any change to the workflow.
   The Greptile text moves to a historical subsection.
4. **Section 8:** the credit-figure rule becomes a review-count rule.
5. **Section 9:** the block report shows the review verdict and its important findings, or "not reviewed".
6. **Change log:** a v1.3 line.

Draw 02 also proposes v1.3 changes: per-language test paths, dataset tests and an exercise format. If both proposals are approved, they land together as v1.3. If only one is, it is v1.3 and the other becomes v1.4.

## Script changes (after approval, tests first)

- `scripts/claude_review.py` (new), with four commands:
  - `bases`: pushes a task's blind base to the review repository, checks it against `baseline-v2/<task>` minus the Greptile file, and records `review.base`;
  - `open`: opens candidate PRs with the v1.2 blind title, body and commit;
  - `dispatch`: starts one workflow run per PR, refuses past `review.approval.reviews` and never dispatches a PR twice;
  - `collect`: reads verdict comments and run artifacts into records.
- `block_pipeline.py records` and `quote_link.py` gain the `review_*` fields. `review-prs`, `reviews` and `request-reviews` refuse with a pointer to the new script: Greptile is retired.
- Unit tests:
  - the verdict rule;
  - the count limit;
  - refusal when `workflow_sha256` doesn't match the committed `review.yml`;
  - the inline schema in `review.yml` matches `verdict.schema.json`.

## Setup steps for the user (no agent can do these)

1. Create the private review repository, or tell me to create it with `gh`. Creating it publishes nothing.
2. In a terminal, run `claude setup-token`. Add the token it prints as a repository secret named `CLAUDE_CODE_OAUTH_TOKEN`. Agents never see or handle the token.
3. Remove the Greptile app from the study repository, whenever you choose.
4. Name a review count for setup and calibration (proposed: 9).

## Open questions for the user and Codex

1. **Model:** `claude-opus-5-5` (proposed: strongest, uses more of the plan per review) or `claude-sonnet-5-5` (lighter on the plan)?
2. **Verdict rule:** is "fixes the issue and no important findings" the right pass bar? Nits never affect the verdict.
3. **Should a block review cover every applicable patch, as in v1.2?** That keeps reviewer-versus-tests agreement measurable. Or only test solves plus the issue-versus-tests tasks?
4. **Two runs per patch** in calibration: enough to see whether the same patch comes out differently, or should it be three?
5. **Not yet verified, to check in the plumbing review:**
   - that the Action accepts a `workflow_dispatch` run with an explicit prompt;
   - that `--json-schema` fills `structured_output` as documented;
   - that `--allowedTools` limits the run to the three read tools.
