# Checking costs more than doing: review cost against inference cost

**Status: first measurement, 2026-12-11.** Numbers come from the committed records of the seven single-task blocks run so far (91 first attempts). Regenerate with `python3 scripts/review_cost.py`; the per-block figures are in [review-cost.json](review-cost.json).

## The finding

Across 91 router calls on real repository bugs, **the inference that wrote the patches cost $10.45** (9 further charges unknown). **Reviewing each of the 70 usable patches once costs $70 at Greptile's Base tier, $210 at Plus and $700 at Apex**: 7, 20 and 67 times the inference.

| | Per test solve (62 solves) | Review's share of the total |
|---|---|---|
| Inference only | $0.17 | — |
| + Base review of every usable patch | $1.30 | 87% |
| + Plus review of every usable patch | $3.56 | 95% |
| + Apex review of every usable patch | $11.46 | 99% |

- **A single cell makes the point.** The median call cost between $0.03 and $0.12 per block. The cheapest solves cost nothing (Architect cheapest on Solar Mini) or a fraction of a cent (Pareto Code low on Claude Haiku 5.5, $0.0024). One Base review costs $1, whatever the patch size.
- **The cheap checker already exists here: the tests.** Each block's frozen test suite runs locally in a few minutes at no marginal charge, and it decides "Solved". The priced reviewer is the expensive part. In ordinary engineering a new change often has no ready test oracle, and review stands in for it, which is when the review bill dominates.
- **"Harder" here means more expensive, not harder to compute.** In complexity theory checking a proposed solution is usually the easy direction (a filled Sudoku is quick to verify). The claim measured here is economic: a general-purpose priced reviewer costs more per patch than a cheap generator does. (The user pointed to a NYT article of 2026-11-06 on the exponential time hypothesis; it was not read for this note.)

| Block | Cells | Inference (known) | Unknown | Usable patches | Test solves | Cheapest solve | Base review, every usable patch | Review ÷ inference |
|---|---|---|---|---|---|---|---|---|
| astropy20969-quote-01 | 13 | $1.341 | 1 | 10 | 10 | $0.0000 | $10 | 7× |
| astropy21004-quote-01 | 13 | $1.550 | 2 | 5 | 0 | — | $5 | 3× |
| pytest15439-quote-01 | 13 | $2.652 | 1 | 11 | 11 | $0.0000 | $11 | 4× |
| pytest15439-quote-02 | 13 | $1.682 | 1 | 11 | 11 | $0.0000 | $11 | 7× |
| pytest15486-quote-01 | 13 | $1.184 | 0 | 12 | 12 | $0.0004 | $12 | 10× |
| pytest15571-quote-01 | 13 | $0.344 | 3 | 10 | 9 | $0.0007 | $10 | 29× |
| xarray11947-quote-01 | 13 | $1.695 | 1 | 11 | 9 | $0.0024 | $11 | 6× |
| **All** | 91 | **$10.45** | 9 | 70 | 62 | | **$70** | **7×** |

Prices: Greptile Pro, $1 per credit; Base 1, Plus 3, Apex 10 credits per review (Greptile docs, read 2026-12-11). The prior-work survey ([prior-work-routing.md](../../../../prior-work-routing.md), outside this repository) found no router study that reports a code-review score; whether any study prices review against generation is still to be checked.

## What the reviewer is worth (so far)

On four calibration patches ([01](../../../manifests/review/greptile-calib-01/README.md), [02](../../../manifests/review/greptile-calib-02/README.md)), Greptile with the rules file agreed with the tests every time, at Base and at Plus: both clean test solves scored 5/5, and both patches that fail tests scored below 5 with findings naming the same defects the tests caught. Without the rules file it docked 23 of 25 clean solves for missing tests that the prompt forbade. On these easy tasks the reviewer added no information the tests lacked; its value would show on patches the tests pass but that are still wrong, or where no tests exist.

## The questions this opens

The cost of a correct, reviewed change is roughly

> total = Σ inference per attempt + (number of reviews) × (price per review at the tier) + (defects that escape review) × (cost of an escaped defect)

and the levers are how cheap the generator can be, which tier reviews, how often a review runs, and how many changes one review covers. Experiments, cheapest first:

1. **Gate review on tests.** Review only patches that pass the tests. Here that would have cut 70 reviews to 62 (11%); on Astropy 21004 it would have saved all five (no solves). The saving grows as tasks get harder. Cost: none; it is a counting exercise on existing data.
2. **Tier against difficulty.** Do Plus or Apex find defects Base misses, and on which tasks? Easy tasks: Base matched Plus on four patches. Hard tasks: run the first hard block's patches at Base and Plus, plus Apex on a few known ones. Cost: about 4 credits per Base calibration, 12 per Plus, 40 per Apex (four patches each).
3. **How big should one review be?** Bundle k independent fixes into one PR and plant known-bad patches among known-good ones; measure how often the reviewer still flags the bad ones as k grows. Baseline branches here hold only the production files, so fixes for different tasks in the same repository (pytest 15439, 15486 and 15571 touch three different files) can share one bundle branch. One review per bundle, so a curve over k = 1, 2, 3 at Base costs a handful of credits.
4. **Cheapest generator plus review against premium alone.** Is "cheapest router + Base review" cheaper per correct, clean result than the premium setting alone? This needs repair attempts, which the current first-attempt protocol excludes, so it would be its own pre-registered arm.

Whatever is run, review spend is reported next to inference spend for every block ([METHODOLOGY.md](../../../METHODOLOGY.md), section 6).
