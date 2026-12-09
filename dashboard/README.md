# Update the router dashboard

Work on branch `results/december-pilot`. Run `python3 scripts/render_log.py` from the repository root. Open `docs/index.html` locally, then commit the input changes and both generated files, `docs/index.html` and `results/experiment-log.html`. GitHub Pages serves the former. The output works offline.

The page layout, styles and filters live in this directory. The Architect attempt table comes from `results/requests.csv`. The matched scoreboard calculation lives in `scripts/scoreboard.py`. Change the source and rebuild; hand edits to the generated HTML disappear on the next review refresh.

## Add an OpenRouter batch

Publish the reviewed ledger on its result branch. Add a sanitized CSV under `results/openrouter/` using the headers and types in `1308.csv`. Use the Architect task identifier exactly, one original request per task and tier. Include failed and empty attempts at their actual cost. Store the generation receipt's served model and billed amount, measured client time, boolean solved status and confidence score if reviewed. Link the immutable source ledger commit. Keep repairs in the experiment ledger separately.

The scoreboard admits a task only with all four arms: Architect economy and balanced, OpenRouter low and medium. It joins on task, base, prompt hash, test hash, 8,192 tokens and a $0.10 buyer budget. Confirm test IDs, extraction rules and controls before adding rows. The Astropy test hash is SHA-256 of the exact upstream test patch bytes. The scoreboard reports per-policy metrics; the Greptile denominator is reviewed patches. A zero-solve policy has undefined cost per solve. The filters below the scoreboard apply only to the detailed Architect request log.
