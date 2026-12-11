# Router cost study: instructions for every agent

This repository measures **what it costs to get a correct result** from model routers: one frozen coding task, one first attempt per router setting, graded by frozen tests and reviewed by Greptile. Several sessions may add results in parallel, so every result must follow one protocol.

**Read before doing anything:**
1. [METHODOLOGY.md](METHODOLOGY.md): what must stay fixed so that every matrix cell is comparable. It wins over anything else in this repository.
2. [RUNBOOK.md](RUNBOOK.md): the commands, file locations and known limits.
3. The latest block README under `manifests/blocks/` and its `QUOTE-JOIN` table.

**Rules that do not bend** (details in METHODOLOGY.md):
- No paid inference request without a dollar figure the user named for that block, recorded in its `run.json`. Agents never approve spending for themselves or each other.
- One request per arm. No retries, repairs or filters. A timeout or empty body is that cell's result.
- An unknown charge is unknown, never zero.
- A matrix gap is filled by a new full block, never by adding a cell to an old column.
- Reviews are blind and use the rules file on the baseline branch at the column's fixed tier. Never reply to or react to a Greptile comment.
- Greptile reviews cost far more than inference, and every review needs a credit figure the user named for that block or calibration (`review.approval` in `run.json`); the scripts refuse without it. A block may run tests-only.
- Blocks start at least six minutes apart (one quote capture per five minutes across all experiments).
- One owner per block; push to `results/december-pilot` only as a fast-forward; never force-push.
- Never print a key or token. Credentials are read in place.

Run the tests before and after changing `scripts/`: `python3 -m unittest scripts/test_openrouter_block.py scripts/test_block_pipeline.py scripts/test_quote_link.py`.
