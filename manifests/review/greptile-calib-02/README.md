# Greptile calibration 02 · rules file at Base

**Run 2026-12-11, 03:05–03:09 UTC.** The same four patches as [calibration 01](../greptile-calib-01/README.md), on fresh PRs (146–149), one Base review each: 4 credits.

## Setup

Identical to calibration 01 except `"effort": "base"` in [config.json](config.json). The instruction text is byte-for-byte the same. Calib baselines are `calib-02/<task>`.

## Result: passes on all four, like Plus

| Patch | Tests | Default (no rules) | Rules, Base | Rules, Plus (calib 01) |
|---|---|---|---|---|
| pytest 15571, Architect cheapest | 211/213 | 4/5 | **4/5**, same two defects | 3/5, same two defects |
| xarray 11947, Architect balanced | 246/250 | 4/5 | **4/5**, cftime `TypeError` | 4/5, same |
| xarray 11947, Auto Code medium | 250/250 | 4/5 (no tests) | **5/5**, no findings | 5/5 |
| astropy 20969, Auto Code medium | 47/47 | 4/5 (no tests) | **5/5**, no findings | 5/5 |

- **Base found every defect Plus found** on these four patches, at a third of the price. Plus graded the two-defect patch one point lower.
- **Base reviews carry no tier badge.** Plus reviews show "Review tier: plus"; Base reviews show nothing. The original default reviews also show nothing, so they were almost certainly Base: the rules file, not the tier, is what changed the scores. The pipeline now records a scored review without a badge as `base`.

## What this sets

Easy and medium tasks are reviewed at Base with the rules file; hard tasks at Plus, and Apex only after its own calibration on the first hard block ([METHODOLOGY.md](../../../METHODOLOGY.md), section 7). Four patches from easy tasks cannot show whether Base misses subtler defects on hard tasks.
