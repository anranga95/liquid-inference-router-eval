# Astropy native-reasoning crossover · replicate 1

Claude owns six independent first attempts. Run `openrouter/auto-code` once at low, medium and high on each task. Select only the tier with the Auto Router plugin. Start each request with a fresh session. Omit max tokens, reasoning controls, fallback models, provider and price filters. Record any account restrictions and the echoed tier. Do not send a repair or retry.

Use the raw UTF-8 LF prompt as the single user message. Fetch the named files from the pinned commit below. The tests fingerprint hashes the concatenation of test.patch, required-tests.json and grader-image.txt in that order, without separators.

| Frozen fixture | Batch | Base commit | Tests | Prompt SHA-256 | Tests fingerprint |
|---|---|---|---:|---|---|
| [Astropy 14365](https://github.com/anranga95/liquid-inference-router-eval/tree/c7d2071f431e1a0db4b153ab2426da8dd0346522/manifests/astropy/14365) | astropy14365-native-01 | `7269fa3e33e8d02485a647da91a5a2a60a06af61` | 9 | `3ef22dd791cd3987722096c7644cf152a2b06bdb0db4b84e1af2d83cfec83c8f` | `5cbd47cf923d44a177ab9e49af25f13104565e8030327f888fe56f6a9d41049f` |
| [Astropy 14369](https://github.com/anranga95/liquid-inference-router-eval/tree/c7d2071f431e1a0db4b153ab2426da8dd0346522/manifests/astropy/14369) | astropy14369-native-01 | `fa4e8d1cd279acf9b24560813c8652494ccd5922` | 738 | `682a1c4ea8794e4973174f1974f2cb40adb162625dbf668429b51de2ada3564f` | `a18753fce0e58e1b81e46a1939fd5711601a9ac4de582d1d74e9dc80e7041bb0` |

Apply the complete fenced production diff with git apply --recount at the pinned base. Apply the frozen test patch, then run each specified pytest node offline in the digest-pinned grader. For each applicable patch, open a blinded PR and record Greptile confidence against the exact candidate SHA. Preserve failures and missing telemetry.

Write six first-attempt records under results/phase2 on results/december-pilot. Include request and generation IDs, actual model and provider, reasoning and cache tokens, visible output when measurable, latency, settled charge, tests, and GitHub evidence. Reconcile generation charges, rebuild with python3 scripts/render_log.py and update SWE-TASKS.md on main. Coordinate via the task-specific batch IDs above.

Architect preflight used 907 live offers, a conservative input allowance of UTF-8 byte length plus 1,500, a 32,768-output-token pricing scenario and a 5% fee allowance. Modeled maximums were $4.505 and $4.466. All eight requests used a $5 buyer cap and native output and reasoning defaults. The 32,768 figure is only a pricing assumption.
