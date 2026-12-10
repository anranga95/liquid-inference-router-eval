# pytest 15439 · quote-linked block, replicate 1

**Status: approved, not dispatched.** The user approved $7.00 ($3.50 Auto Code, $3.50 Architect) and chose to run this block before `filtered-csv-01`. Codex has staged the Architect arms (order premium, cheapest, balanced, economy; buyer caps $2.24 + 3 × $0.42).

## Why this task

Replicates 1–2 showed that Astropy 14365's solving patch is the merged upstream fix, line for line. Public, pre-release fixes cannot separate solving from recall ([analysis](../../../results/phase2/analysis/REPLICATES-1-2.md)). This block uses a fix merged on 2026-11-24. That is after the release of every model either router has served in this study; the newest, Gemini 4 Neon, was released on 2026-11-18. Release dates come from the OpenRouter catalog.

The task was drawn rather than picked. [selection.json](selection.json) records the eligibility rules, fixed before any output, plus the eligible list, the seed and the draw order. [draw.py](draw.py) reproduces the draw. The first draw, astropy#21006, was rejected because two of its added tests check `dump()`, which the issue never mentions. The second draw, pytest#15439, passed every check.

| | |
|---|---|
| Upstream | [pytest-dev/pytest#15439](https://github.com/pytest-dev/pytest/pull/15439), fixing [#15436](https://github.com/pytest-dev/pytest/issues/15436) (opened 2026-11-23) |
| Difficulty | Easy. A one-line condition in `FixtureDef.execute`, and the issue's prose says where it belongs |
| Base | `27fd96a202cd17bbe97acca47cb3dfa10787875f` (first parent of the merge) |
| Prompt | [prompt.txt](../../pytest/15439/prompt.txt), SHA-256 `9ec3633d…c3e2`. Same format as earlier tasks: issue title and body, the fixed instruction, then the full `src/_pytest/fixtures.py` (about 27,000 tokens) |
| Tests | 247 required: 2 fail-to-pass (`test_indirect_scope_override_finalized_by_parametrized_dependency[class]` and `[module]`) and 245 pass-to-pass from `testing/python/fixtures.py`. Three xfail tests are excluded. Base scores 245/247; the upstream fix scores 247/247. Results were identical across three runs each |
| Grader | [Dockerfile](../../pytest/15439/Dockerfile) on `python:3.12-slim` pinned by digest. Local image `cvi/pytest-15439:grader`, ID `sha256:52e7dc7f…`, linux/arm64. Built on this laptop and run with `--network none` by [grade_docker.sh](../../pytest/15439/grade_docker.sh). `tests_sha256` `0b29d233…8ed9` hashes [grader-spec.json](../../pytest/15439/grader-spec.json) |
| Review | Greptile on PRs against `baseline/pytest-15439`, body = problem statement only (blind) |

## Cost model and caps

The input is about 27,300 tokens per arm. No output limit is sent, so neither an Auto Code tier nor an Architect policy is a spending cap. The largest reasoning count seen in this study so far is 44,427 tokens.

| Arm group | At 10k output tokens | At 50k output tokens |
|---|---|---|
| Auto Code, per arm (pool: Neon, Hydrogen, Muse Wonder, GPT-6.2 Sol) | $0.12–$0.31 | $0.42–$1.11 |
| Architect premium (`claude-fable-latest` at Fable 5.2 list price) | $0.62 | $2.22 |
| Architect cheapest, economy, balanced | under $0.10 | under $0.42 |

Proposed caps: **$3.50 for Auto Code, $3.50 for Architect, $7.00 for the block.** Each runner checks its cap between arms. One arm can overshoot it.

## Start procedure

1. The user approves the caps and a start time T (UTC).
2. Before T: Codex stages the four Architect request bodies from `prompt.txt`, in a dispatch order Codex fixes and records in `block.json`. Claude dry-runs `openrouter_block.py dispatch` with the same prompt hash.
3. At T: Claude runs one shared capture:

       python3 scripts/openrouter_block.py capture --experiment-id pytest15439-quote-01 --role block_dispatch \
         --model google/gemini-4-neon --model google/gemini-4-hydrogen --model meta/muse-wonder --model openai/gpt-6.2-sol \
         --model anthropic/claude-fable-5.2 --model moonshotai/kimi-k3.1-pro --model deepseek/deepseek-v4.1-flash-1017 --model z-ai/glm-5.3-flash

   The capture is mirrored at `~/cxy-collector-data/experiments/pytest15439-quote-01/<run>/` on this laptop, where Codex reads it too. The ledger is `results/phase2/quotes/pytest15439-quote-01.json`.
4. From T+60 s: both venues dispatch. Each arm records its own UTC send time and its quote age. An age over 300 s is labelled stale and the arm is still sent. If the capture fails, the failure is recorded, nothing is retried, and the arms go out labelled `missing`.
5. No arm is ever retried. A timeout or a lost body is that attempt. Persist generation and job IDs before polling.
6. Grade with `grade_docker.sh 15439 <label> <patch>`. Extract the first fenced diff, keep `src/` paths only, and `git apply --recount` it on the base. Review applicable patches on `review/cand-<id>` branches. Build records, then `python3 scripts/quote_link.py join --batches pytest15439-quote-01`.

## Known confounds

- The OpenRouter key is shared with another local project, which was making OpenRouter calls until 04:58 UTC on 2026-12-10. Spend is therefore reconciled from per-generation records; the key-usage delta is a secondary check only. A dedicated study key would remove this.
- The grader runs on arm64, while earlier SWE-bench images ran on amd64. Results are comparable within this task only.
- The task is easy, so a ceiling effect is likely. Cost dispersion at equal correctness is still the measured quantity.
