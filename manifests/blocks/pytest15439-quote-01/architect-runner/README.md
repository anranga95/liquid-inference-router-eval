# Architect sender for pytest15439-quote-01 (historical)

`armed.py` and `run.py` are the block-specific scratch scripts Codex used to send the four Architect arms on 2026-12-10 at 20:01 UTC, copied unchanged from `/private/tmp/pytest15439-architect-bodies/` before temporary storage could reclaim them. They hold paths and caps for that one block and are kept as a record, not for reuse. See [the hand-over note](https://github.com/anranga95/liquid-inference-router-eval/blob/3dc44b8/handoffs/architect-handover.md).

`staged-bodies.sha256.json` holds the SHA-256 of each staged request body. `scripts/openrouter_block.py dispatch --router architect` rebuilds the same bytes from the frozen prompt and the caps, and a test checks that.

The raw responses stay local, in `OpenRouter/run-phase2-linked/blocks/pytest15439-quote-01/architect-codex-scratch/`.
