# Running a block: one operator, every venue

Since 2026-12-10 one Claude session runs the whole study. Codex handed the Architect side over ([note](https://github.com/anranga95/liquid-inference-router-eval/blob/main/handoffs/architect-handover.md)) and no longer dispatches, stages or writes here. There is no claim, hold or start-time relay any more: one command captures quotes and dispatches every venue.

**Protocol:** [METHODOLOGY.md](METHODOLOGY.md) says what must stay fixed so every matrix cell is comparable; this runbook says how to run it.

**The question:** what does it cost to get a correct result? Each block sends one frozen prompt once to each router setting, grades the returned patch against frozen tests, and records served model, tokens, bill, test result and a blind Greptile review, linked to a quote capture taken a minute before dispatch.

## Rules that do not bend

- **No paid request without a figure the user named for that block.** Record their words and the time in the manifest's `approval.source`. An approval covers that block only. `start_block.py` refuses to start a router with no figure.
- **One request per arm. No retries, repairs, output limits, reasoning hints, price or provider filters.** A timeout or lost body is that arm's result.
- **An unknown charge is unknown.** Never zero. Ratios that include one are reported as unresolved.
- **Blind review.** Every candidate PR has the same title pattern, body and commit message, and nothing that names the venue.
- **Fetch before planning.** `git fetch` and re-read the block state first.
- **Never print a key or token.** Credentials are read in place.

## Venues

| `--router` | Venue | Arms | What is sent besides the prompt |
|---|---|---|---|
| `architect` | Architect (Liquid Inference exchange) | cheapest, economy, balanced, premium | `model: architect.auto:<policy>` and a per-arm buyer cap; all four go out together |
| `auto-code` | OpenRouter Auto Code | low, medium, high | plugin `auto-router`, `cost_tier` |
| `jev-router` | TypeSafe Jev Router | low, medium, high | plugin `jev-router`, `cost_tier` |
| `pareto-code` | OpenRouter Pareto Code | low, medium, high (in that order) | plugin `pareto-router`, `min_coding_score` 0.2, 0.5, 0.8 |
| `cloudflare-auto` | Cloudflare AI Gateway Auto | default | nothing; needs the gateway set up, see below |

Jev Router is the decision model behind Auto Code, so those two are not independent routers. The definitions live in one table, `ROUTERS` in `scripts/openrouter_block.py`.

## One block, start to finish

1. **Manifest.** Copy `manifests/blocks/run.template.json` to `manifests/blocks/<block-id>/run.json` and fill it in. Use a new ID for every replicate; a block that has been dispatched cannot be started again.
2. **Dry run, unpaid.** `python3 scripts/start_block.py --block <id> --dry-run` prints each router's request and reads the balances. Before approval it plans with each router's `proposed_usd`; a paid start uses only `approved_usd`.
3. **Approval.** Put the caps to the user, get a named figure, write it into `approval` and the routers' `approved_usd`. Commit the manifest.
4. **Start, in the background.** `python3 scripts/start_block.py --block <id> --t +7m`. It captures quotes at T (and extra panels at T − 310 s if listed), then dispatches every router at T + 60 s. Allow ten to fifteen minutes.
5. **After dispatch**, in order:

       python3 scripts/block_pipeline.py extract    --block <id>
       python3 scripts/block_pipeline.py grade      --block <id>     # local Docker, no network
       # review steps only in a block the user approved Greptile credits for (review.reviewed true); the default is tests-only (METHODOLOGY v1.2):
       python3 scripts/block_pipeline.py review-prs --block <id>     # pushes review/cand-* branches and opens PRs; refuses a tests-only block, a base that is not blind, or a rules file that differs from review.config_sha256
       python3 scripts/block_pipeline.py reviews    --block <id>     # repeat until every PR is scored; Greptile takes a few minutes
       python3 scripts/block_pipeline.py request-reviews --block <id>  # only if Greptile skipped PRs (e.g. no credits): one '@greptileai review' comment each, then run reviews again
       python3 scripts/block_pipeline.py records    --block <id>
       python3 scripts/quote_link.py join --scheduled ~/cxy-collector-data/history --batches <id>

6. **Commit** the records, evidence, the quote ledger and the capture (`git add -f results/phase2/quotes/captures/experiments/<id>`), then report: what each router picked, what it cost, what solved, and anything not run and why. Push to `results/december-pilot` when the user says so.

`python3 scripts/block_pipeline.py status --block <id>` shows one line per arm at any point.

## What a task needs before it can be a block

In `manifests/<repo>/<number>/`: `prompt.txt`, `task.md` (the problem statement, used as the blind PR body), `test.patch`, `required-tests.json`, `grader-image.txt`, `base.txt`, `grade_docker.sh` and `grader-spec.json` (hashes of the grader files). On GitHub, only for a reviewed block: a blind `baseline-v2/<task>` branch holding the license, the production files at the base commit and the review rules file `.greptile/config.json`, and nothing else (no README, workflow or history). Branches exist for the 11 tasks run so far (`block_pipeline.py blind-baseline --block <id>` builds one for an older block). Set `review.baseline` to `baseline-v2/<task>`, `review.tier` (base for easy and medium tasks, plus for hard; METHODOLOGY.md section 7) and `review.config_sha256` (SHA-256 of `manifests/review/rules/<tier>.json`) in `run.json`, then run `python3 scripts/block_pipeline.py rules-baseline --block <id>`; it creates the branch from `baseline-v1/<task>` or `baseline/<task>` (never changed, since old PRs target them) or checks an existing one. The local Docker image named in `grader-image.txt` must exist on this machine.

Frozen in this form so far: `manifests/pytest/15439`, `manifests/astropy/21004`, `pytest/15571`, `pytest/15486`, `astropy/20969`, `xarray/11947`, and (2026-12-11, SWE-bench images, same pytest command as the pilot) `xarray/4629`, `astropy/14365`, `astropy/14369`. Astropy 21004's freeze workspace, discovery runs and Docker build log are in `OpenRouter/run-phase2-astropy21004/`; the base and fix runs for the three SWE-bench tasks are in `OpenRouter/run-phase2-refreeze/`. The other pilot tasks (`manifests/astropy/12907` and the rest) have prompts and tests here but no grader in this form yet; repeating one means freezing it first.

## Where things are

- **Dispatch output** (raw responses, never committed): `OpenRouter/run-phase2-linked/blocks/<id>/`, with working files in `pipeline/` and logs in `logs/`.
- **Records:** `results/phase2/<id>-<venue>-<arm>.json`; receipts and test logs in `results/phase2/evidence/`.
- **Quotes:** ledger `results/phase2/quotes/<id>.json`, captures mirrored to `~/cxy-collector-data/experiments/<id>/`, joined table `results/phase2/quotes/QUOTE-JOIN-<id>.md`.
- **Credentials, by name:** `OPENROUTER_API_KEY` in `Inference/.env` (shared with another project, so spend is summed from each arm's own bill); `LIQUID_INFERENCE_API_KEY` in `Inference/Architect/.env`; collector URL and token in `~/.config/cxy-collector.env`.
- **Tests:** `python3 -m unittest scripts/test_openrouter_block.py scripts/test_block_pipeline.py scripts/test_quote_link.py`.

## Known limits and settled questions

- **The quote collector takes one experiment capture per five minutes, across all experiments, with no override.** Do not start two blocks within six minutes of each other. Each capture holds at most eight endpoint panels.
- **A router's later arms can be older than the 300-second quote limit**, because arms within a router run in sequence. They are labelled stale, not dropped.
- **The Architect path in the shared runner first ran on `pytest15439-quote-02`** (2026-12-10). Its request bodies equal Codex's replicate-1 bodies byte for byte, and the same policies served the same models. The HTTP client differs (`urllib`, not `requests`). See [that block's notes](manifests/blocks/pytest15439-quote-02/README.md).
- **Architect returns HTTP 524 for any request that runs past about 125 s** (Cloudflare's origin timeout; requests are not streamed). Economy has done so on most blocks (most recently xarray 11947) and premium on two (Astropy 14369, Astropy 21004). That is the arm's result: no retry, charge unknown.
- **Architect can also answer HTTP 503 within seconds** with `"code":"overloaded"`, `"retryable":true` and `Retry-After: 2` (first seen on pytest 15571, three of the four arms). The runner never retries, so that is the arm's result: charge unknown, recorded as "HTTP 503 overloaded".
- **Twelve Architect arms have unknown charges:** nine timeouts (pytest 15439 economy in both replicates, Astropy 14369 economy and premium, Astropy 14365 quote-02 economy, Astropy 21004 economy and premium, Astropy 20969 economy, xarray 11947 economy) and three HTTP 503 `overloaded` replies (pytest 15571 premium, economy and balanced). On 2026-12-10 the user decided not to pursue them with Architect billing. They stay unknown in the records and their ratios stay unresolved.
- **The pre-registered task draw is exhausted** (2026-12-11). All nine draws are checked: six accepted and run, three rejected under (b) (Astropy 21006, xarray 11983, Astropy 21053). See [the draw status](manifests/draw/2026-12-10-draw-status.json). Another task needs a new pre-registered draw, which is the user's decision; replicate blocks on the six accepted tasks need no new draw.
- **Core matrix tests-only; blind baselines (METHODOLOGY v1.2, 2026-12-11).** The user adopted: blocks run tests-only by default; no existing review is re-scored (labels in `results/phase2/analysis/review-labels.csv`, from `scripts/review_labels.py`); reviews only on `baseline-v2/<task>`. Every older review base carried the pilot README naming the study, so every score so far is flagged `baseline_leak`. Review PRs still live in this study repository, whose `main` describes the study; a separate review repository would remove that last leak and is the user's call. Review study plan: [REVIEW-POLICY.md](results/phase2/analysis/REVIEW-POLICY.md).
- **Greptile needs its own figure (2026-12-11 night).** `review-prs`, `request-reviews` and `greptile_calib.py open` refuse unless the user's credit figure is recorded (`review.approval` in `run.json`, `approval.json` for a calibration). Tonight used 88 credits: 41 backlog re-reviews, 8 calibration PRs (12 Plus + 4 Base credits) and 27 block PRs (25 Base, 2 Plus).
- **Greptile review standard (calibrations 01 and 02, 2026-12-11).** With no config, Greptile docks every patch for adding no tests, which the frozen prompt forbids. The rules file removed that finding on both clean patches tested and kept both test-failing patches below 5/5, at Base and at Plus alike ([01](manifests/review/greptile-calib-01/README.md), [02](manifests/review/greptile-calib-02/README.md)). Base reviews show no tier badge, and neither do the reviews from before 2026-12-11, which were therefore Base with no rules file (`default-v0`). Never reply to a Greptile comment: it learns from replies, which would change the reviewer between blocks.
- **Cloudflare Auto has never run.** It needs an AI Gateway with logging on, Unified Billing credits, an API token with AI Gateway Run and Read, and `~/.config/cloudflare-aig.env`. Only the account owner can set that up.
- **`openrouter/auto`** (the general router) is not in the table. It was offered once and not approved.
- **The filtered-CSV task** on branch `codex/architect-next-crossover` was never run and has no approval.
- **History:** `manifests/blocks/pytest15439-quote-01/` is the last block run under two operators. `manifests/blocks/pytest15439-quote-02/` is the first single-operator block and the worked example of `run.json`.
