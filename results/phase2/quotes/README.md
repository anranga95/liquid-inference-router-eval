# Quote evidence for phase-two blocks

Advertised quotes only. Nothing here is an execution price, and a captured ask is not proof it was still available at dispatch.

**Before a block.** Agree one shared experiment ID (the batch ID, for example `astropy14365-native-02`). Claude, as collector owner, takes one capture on the collector host (the Mac mini, SSH alias `mini`) immediately before dispatch:

```bash
python3 scripts/openrouter_block.py capture --experiment-id <id> --model <exact catalog ID> ...
```

It measures this machine's clock offset from the collector host, runs `capture-experiment --phase pre` there once, mirrors the capture into `quotes/captures/experiments/<id>/<run>/`, and records the run ID, manifest path, manifest SHA-256, exit code and clock offset in `quotes/<id>.json`, the block's quote ledger. Exit 3 (incomplete) and 75 (collector busy) are recorded as they are. Do not retry in a loop and do not substitute another capture. Commit and push the ledger and capture so the other agent can read them.

To record a capture taken by hand instead, use `python3 scripts/quote_link.py attach --experiment-id <id> --exit-code <code> --summary '<the JSON line it printed>' --manifest-copy <local manifest.json>`.

**At each arm's dispatch.** Each arm records its own `dispatch_utc` from the client clock immediately before the request, then its quote age against the capture's completion time (corrected by the ledger's clock offset) and `quote_evidence_at_dispatch`: `fresh` at or under the ledger's `max_quote_age_s` (300 s), otherwise `stale`, or `missing` without a manifest. Stale or missing evidence never blocks the treatment; it is labelled. `openrouter_block.py dispatch` does this for the Auto Code arms.

**In each attempt record.** Both agents add these fields (they are in `record.template`):

| Field | Meaning |
|---|---|
| `experiment_id` | The shared block ID |
| `quote_capture_run_id`, `quote_manifest`, `quote_manifest_sha256` | From the `attach` output; null when no capture exists |
| `dispatch_utc` | Client clock immediately before the request was sent |
| `dispatch_time_source` | For example `runner_clock_before_post` |
| `quote_age_at_dispatch_s`, `quote_evidence_at_dispatch` | Age of the shared capture at this arm's dispatch, and fresh, stale or missing |

**After grading.** Rebuild the join:

```bash
python3 scripts/quote_link.py join --scheduled <archive history folder>   # --collector-data defaults to quotes/captures
```

It writes `quote-join.csv` and `QUOTE-JOIN.md`, the one-row-per-first-attempt table. [GAPS.md](GAPS.md) lists what it cannot yet show. For each attempt it uses the coordinated capture named on the record, checks every book against the manifest hash, and measures quote age and ask expiry against that attempt's own dispatch time. A capture received after dispatch is reported as missing evidence. Records without a coordinated capture fall back to the newest scheduled-archive book before dispatch and are labelled `scheduled_archive`.

`model-aliases.json` lists the hand-checked venue identifiers used for list-price lookups. Add a row when a router selects a new model; a panel fetched after that discovery is later evidence, not a pre-request quote.

Tests: `python3 scripts/test_quote_link.py`.
