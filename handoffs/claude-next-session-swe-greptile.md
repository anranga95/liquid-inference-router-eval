# Handoff: SWE + Greptile analysis, "The Cost of a Correct Result"

You are continuing the study "The Cost of a Correct Result", which compares price dispersion, routing and market design across Architect / Liquid Inference, OpenRouter and Vercel on frozen SWE-bench tasks. **You (Claude) own OpenRouter Auto Code and the quote join. Codex owns Architect.** Treat Architect workspaces as read-only, and coordinate through `SWE-TASKS.md` on main.

## Read first, in this order

1. Run `git fetch` in both checkouts below. Codex pushes independently, so fetch before you plan anything.
2. `SWE-TASKS.md` on main, the tracker.
3. On `results/december-pilot`:
   - `results/phase2/quotes/QUOTE-JOIN.md`: replicate 1, with 21 native first attempts.
   - `results/phase2/quotes/QUOTE-JOIN-quote-02.md`: the quote-linked replicate 2 block.
   - `results/phase2/quotes/GAPS.md`: the open evidence gaps.
4. `_Workspace/WORKING-AGREEMENT.md` and the workspace `AGENTS.md`, for the cross-agent rules.

## Where things live

| What | Path |
|---|---|
| Main clone (tracker, handoffs) | `/Users/anr/Documents/Lab/Research/Inference/OpenRouter/liquid-inference-router-eval` (branch `main`) |
| Results worktree (records, evidence, join, dashboard) | `/Users/anr/Documents/Lab/Research/Inference/OpenRouter/cvi-quote-linkage`. Local branch `claude/cvi-quote-linkage`; push with `git push origin HEAD:results/december-pilot` |
| Astropy grading workspace | `/Users/anr/Documents/Lab/Research/Inference/OpenRouter/run-phase2-astropy` |
| Quote-linked OpenRouter runner outputs | `/Users/anr/Documents/Lab/Research/Inference/OpenRouter/run-phase2-linked/blocks/<experiment_id>/` (`block.json`, `responses/*.raw`, `*.claim`) |
| Scheduled quote archive (read-only, laptop launchd job every 15 min) | `/Users/anr/Documents/Lab/Markets/3-Index/research/inference/history` |
| OpenRouter key | `/Users/anr/Documents/Lab/Research/Inference/.env` (`OPENROUTER_API_KEY`). Never print or commit it |

## Tooling, all working

**Grading**, in `run-phase2-astropy`:
- `python3 extract_apply.py <task> <label>` reads `responses/<label>.raw`, takes the first diff block, allows production paths only, and runs `git apply --recount` against `tasks/<task>/basefiles`.
- `./grade_docker.sh <task> <label> patches/<label>.diff` applies the patch and the frozen test patch, then runs the pinned pytest node IDs offline in the digest-pinned SWE-bench image. It writes `grades/<task>/<label>.{log,json}`.
- A **solve** means test exit 0 and every pinned test passed.

**Greptile review:**
- For each applicable patch, create a branch `review/cand-<6 hex>` off `origin/baseline/astropy-<task>` with a single commit, "Submit candidate patch". Do this in a temporary worktree.
- Open a PR against `baseline/astropy-<task>`:
  - title: `Astropy <task> · cand-<id>`
  - body: `out/body-<task>-low.md`, which is the problem statement only. Keep it blind: no venue, model or tier.
- Append `label cand sha url` to `out/prs.txt`.
- Greptile usually reviews within about 2 minutes.
- Collect reviews with `python3 build_records_q02.py --reviews`. It requires the reviewed commit to equal the candidate SHA.

**Records:** the template is `build_records_q02.py`, which reads the runner's `block.json`. It writes these into the results worktree:
- the records: `results/phase2/<batch>-openrouter-<tier>.json`;
- the evidence: `evidence/openrouter-a<task>-q02-<tier>/{receipt.json,tests.log}`.

Reasoning text is never copied into receipts.

**Join and dashboard**, in `cvi-quote-linkage`:
- `python3 scripts/quote_link.py join --scheduled <archive>` rebuilds replicate 1. Use `--batches quote-02` to rebuild only that block; it writes the `-quote-02` files.
- Then run `python3 scripts/render_log.py`.
- Tests: `python3 scripts/test_quote_link.py` (10 pass; there is no pytest).

**Dispatch:** `python3 scripts/openrouter_block.py dispatch --experiment-id ... --replicate N --task ... --prompt ... --prompt-sha256 ... --approved-usd X`. The runner:
- checks the prompt hash and randomizes arm order with a recorded seed;
- sends `cost_tier` only (no max_tokens, reasoning, provider or model filters);
- uses an exclusive claim file per tier;
- labels quote freshness at dispatch (limit 300 s);
- writes each raw body once before parsing.

Tier confirmation comes from the response echo at `openrouter_metadata.pipeline[0].data.cost_tier`:

| Requested tier | Echo |
|---|---|
| low | `auto-code-low` |
| medium | `auto-code` |
| high | `auto-code-high` |

## The quote collector: read this before planning any block

- **The Mac mini is retired.** It lost network mid-capture on 2026-12-10 around 03:57 UTC. Do not `ssh mini`, and do not rely on anything that lives there.
- **The user is migrating the collector (`anranga95/cxy-collector`) to a Cloudflare Worker, and asked that we wait.** Do not build new capture infrastructure. Do not start a block that needs a coordinated pre-dispatch capture until that Worker exists, or until the user says otherwise.
- `openrouter_block.py capture` currently shells out to `ssh <host> capture-experiment`. It must be pointed at the Worker (or a laptop install) before the next quote-linked block.
- In the meantime, only the laptop's scheduled archive is available as quote evidence, a catalog snapshot every 15 minutes.
- A stopped side session left an unpushed branch, `fix/pace-from-actual-send`, in its scratchpad clone. It paces captures from the actual send time, may be useful for the Worker port, and was not verified under load.

## Evidence so far

**Replicate 1 (native-01): xarray 4629, Astropy 14365 (medium) and 14369 (hard).**
- 21 first attempts, 10 solves, 10 reviewed solves.
- Architect settled $0.366812329, plus 2 unknown charges (HTTP 524 timeouts).
- Auto Code settled $2.1341195. Two duplicate calls ($0.410527) sit on a separate spend line.
- The #14369-low response body was lost and is ungraded.
- Excluded: the 77 archived requests and the 5 historical general-Auto Kimi pairs.

**Replicate 2 (`astropy14365-quote-02`), split in time across venues, about 30 minutes apart.**

Architect (Codex), 03:36 UTC, with fresh quotes (30–31 s old):

| Tier | Tests | Greptile | Settled |
|---|---|---|---|
| premium | 9/9 | 5/5 | $0.238 |
| balanced | 8/9 | 5/5 | — |
| cheapest | 8/9 | 5/5 | — |
| economy | HTTP 524 | — | unknown charge |

Auto Code (Claude), 04:04–04:07 UTC. Quotes are stale (about 29–31 minutes old) because the capture failed:

| Tier | Model | Tests | Greptile | Settled | PR |
|---|---|---|---|---|---|
| low | Muse Wonder | 9/9 | 5/5 | $0.080308 | #69 |
| medium | Gemini 4 Hydrogen | 8/9 | 5/5 | $0.050571 | #70 |
| high | Gemini 4 Neon | 9/9 | 5/5 | $0.157527 | #71 |

Findings worth analysing:
- **Greptile does not discriminate on Astropy 14365.** Every reviewed patch scored 5/5, including all four that fail one pinned test (Architect 8/9 ×3 in replicate 1, 8/9 ×2 in replicate 2, and Auto Code medium). The frozen tests are the binding quality signal; Greptile acts as a sanity layer.
- **Gemini 4 Hydrogen fails `test_roundtrip[True]` in both replicates.**
- **Gemini 4 Neon is deterministic here.** Its replicate 2 high patch is byte-identical to its replicate 1 low and medium patches.
- **The router's choice of model drives the bill, not the tier name.** Medium (Hydrogen) was the cheapest arm, and low (Muse Wonder) was cheaper than high (Neon). Reasoning tokens explain the bills. These runs cannot establish causes.
- **Architect has timed out (HTTP 524) on 3 of its 12 Astropy cells:** 14369 economy, 14369 premium and quote-02 economy, all with unknown charges. Economy timed out on 2 of its 3 Astropy cells. (Corrected: this line first said economy timed out on 3 of 6.)

## Open items

1. Re-check a $0.002303155 discrepancy in key usage: the key rose $0.290709155 over the quote-02 Auto Code arms, against $0.288406 in generation charges.
2. Codex needs to fill `quote_capture_run_id` and `quote_manifest_sha256` on its four quote-02 Architect records. The join currently takes them from the block ledger and says so.
3. Muse Wonder had no endpoint panel in any capture. Architect's public asks carry no supplier ID, so the provider match is unverifiable.
4. Three Architect timeout charges are unknown: the two #14369 cells and quote-02 economy.

## Rules that still apply

- **No paid dispatch without an explicit yes from the user in this chat that names the dollar limit.** Approval does not carry over between blocks or sessions.
- Never retry an arm. A timeout or lost body is recorded as that attempt. Persist job and generation IDs before polling, and reconcile uncertain outcomes before submitting again.
- Keep three comparisons separate: same-model pricing, native routing, and fixed-budget completion.
- Vercel's first workstream is a same-model comparison, and only after its controls and billing telemetry are verified.
- Broker economics and batch auctions stay downstream.
- Label any cross-venue repricing as hypothetical. Do not rank venues on 1–3 tasks.
- Do not message other sessions or start background jobs unless the user asks.

## First move in the new chat

Fetch both checkouts and read the three files above. Then give the user a short status and ask which of these to do next:

- (a) analysis only, at no cost: Greptile against the frozen tests, cost per solve, and reasoning tokens against the bill, across both replicates;
- (b) plan replicate 3 or a new frozen task, to dispatch once the Cloudflare collector exists;
- (c) scope the Vercel same-model controls.
