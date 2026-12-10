# pytest 15439 · quote-linked block, replicate 2

**Status: run 2026-12-10.** Approved $15.25 by the user at 21:31 UTC. One operator, one start command: `start_block.py --t +7m`. Captures at 21:33:56 (extra panels) and 21:39:06 UTC (block), dispatch on all four venues at 21:40:05 UTC. Joined table: [QUOTE-JOIN-pytest15439-quote-02.md](../../../results/phase2/quotes/QUOTE-JOIN-pytest15439-quote-02.md).

Same frozen prompt, tests, grader, review instructions, Architect buyer caps and quote panels as [replicate 1](../pytest15439-quote-01/). Only the experiment ID, the replicate number, the arm order seeds and the session IDs differ.

## First live use of the Architect path in the shared runner

Replicate 1's Architect arms went out through Codex's own sender. This block sent them through `scripts/openrouter_block.py dispatch --router architect`. Compared with Codex's run:

| | Replicate 1 (Codex's sender) | Replicate 2 (shared runner) |
|---|---|---|
| Request bodies | SHA-256 in [staged-bodies.sha256.json](../pytest15439-quote-01/architect-runner/staged-bodies.sha256.json) | identical, all four |
| Headers | `x-architect-explain: true`, fresh 32-hex `x-session-id` | same |
| Timeout, gap between arms | 900 s, 250 ms | same |
| HTTP client | `requests` | Python `urllib` (different User-Agent and Accept-Encoding) |
| Stored body | wrapped as `{"body", "status", "seconds"}` | raw bytes, hashed at dispatch |
| Offer book used for the quote join | Codex's own save ~25 s before sending | shared block capture ~59 s before sending |
| Router version in receipts | 8 | 8 |
| cheapest | solar-mini-4.5, 21 eligible, $0 | same model, 21 eligible, $0 |
| balanced | kimi-k3.1-pro on marscompute, 5 eligible | same model and supplier, 5 eligible |
| premium | claude-fable-latest, 1 eligible | same model, 1 eligible |
| economy | HTTP 524 after 125.3 s, no receipt | HTTP 524 after 125.6 s, no receipt; body is Cloudflare's plain-text `error code: 524` |
| Receipt fields | — | same keys, plus `charge.cache_usd` and `charge.uncached_usd` on balanced, which used a cache |

Two things changed that are not the runner:

- **Balanced hit a supplier prompt cache.** 23,040 of 23,175 input tokens were billed as cached (receipt `charge.cache_usd` $0.0034 against $0.0498 uncached). The exchange's own response cache was off (`response_cache: false`), so this is marscompute's prompt cache. What filled it is not observable: it may be replicate 1's identical prompt 1 h 39 min earlier, or the economy arm sent 255 ms before it. Replicate 1's balanced arm had no cached tokens. Its bill is therefore not comparable on price alone.
- **Output length moved a lot within the same model.** Premium wrote 4,753 tokens against 11,646; balanced 4,908 against 1,342.

Economy has now returned HTTP 524 on the last four Architect blocks (Astropy 14369 native-01, Astropy 14365 quote-02, both pytest 15439 replicates), each after about 125 s. It last completed on xarray 4629 and Astropy 14365 native-01, serving glm-5.3-flash. Its charge stays unknown and its ratios unresolved.

## Policy confirmation

Architect receipts carry the applied policy in `exchange.addressing.auto.policy` for the auto-scored policies. The join used to label every Architect row *requested only*; it now confirms balanced and premium from that field (replicate 1 relabelled too). Cheapest is matched by the plain router (`match_type: router`) and carries no policy, so it stays *requested only*.

## Spend

OpenRouter: the nine arm bills sum to $1.148679175, equal to the shared key's usage rise over the block window, so no other traffic used the key. Architect: $0.533358739 settled plus economy unknown (at most its $0.42 buyer cap).
