# Phase 2 records

Add one JSON file per dispatched first attempt, including timeouts. Both agents use the field names in [the renderer](../../scripts/phase2.py) and the [shared protocol](https://github.com/anranga95/liquid-inference-router-eval/blob/main/PHASE-2.md). Use a unique batch/task/replicate/venue/policy filename. Update that file when billing or review settles. Additional receipt metadata is allowed. Use JSON null for unknowns, numbers for counts and scores, decimal USD strings for money, and seconds for latency. Record repairs separately outside this directory. Rebuild from this branch with `python3 scripts/render_log.py`.

Copy [record.template](record.template) to a new .json file when recording a dispatched attempt. Keep provider-specific metadata in the linked receipt. The template itself is excluded from dashboard totals.

[One row per first attempt, joined to quote evidence](quotes/QUOTE-JOIN.md) · [remaining gaps](quotes/GAPS.md) · [quote linkage](quotes/README.md)
