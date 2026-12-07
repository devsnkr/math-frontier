# Explaining what the campaign has not explained

A campaign accumulates *observations*: a fitted law, a constant that keeps reappearing, a quantisation, an
object that is always extremal. Some are deep, most have a mundane explanation, a few are coincidences. This
file is the procedure for telling them apart and for turning the explainable ones into results — without the
campaign getting stuck on one of them. Read it when a pattern reaches V1, or when the user asks "what does this
mean / why is it so".

## Contents
- [The register](#the-register) · [The explanation ladder](#the-explanation-ladder) ·
  [Anti-fixation](#anti-fixation) · [Worked example](#worked-example)

## The register

Keep the open questions in one place the next session reads first — a section "Not explained" in `HANDOFF.md`
(and in any project orientation file the user keeps). One entry per observation, three fields:

1. **Observation** — with its evidence level and sample size.
2. **Already excluded** — every explanation that was tested and failed, with the decisive number.
3. **Next testable step** — a computation that would move it, not a wish.

An entry without field 3 is not an open question, it is a mood; either find the step or drop the entry.
Rewrite the register when something is explained — move it to "established" with its level — so it stays short.

## The explanation ladder

Climb in this order. The early rungs are cheap and kill or explain most observations; the later ones are where
real results come from, but only after the early ones are done.

1. **Is it real?** Out-of-sample test with weights fixed in advance; pre-register the falsification threshold
   *before* looking at the new data. A pattern that only holds in-sample is not yet an observation.
2. **Is it forced by the encoding?** Before looking for dynamics, ask whether the pattern follows from how the
   data is *represented* — the alphabet, the counting rule, a symmetry of the labelling. Such facts are often
   provable in a few lines (a combinatorial lemma) and are then V3 at once. Try a change of variables that
   makes the constraint visible (differences, signs, residues mod small n).
3. **Is the fitted constant a secant?** If a coefficient moves between datasets, plot the quantity against the
   covariate that differs between them; a linear fit across a concave/convex relation produces dataset-dependent
   "constants". Replace the line by the curve, or by a model with a structural term, and re-test across datasets.
4. **Isolate.** Measure each constant on the sub-population where the model predicts it alone (the other
   terms vanish there). The spread there is the honest uncertainty of the constant.
5. **Mechanism.** Tie each term to measurable dynamics or geometry of individual objects (time between events,
   energy exchange, arc length on a reduced space). Report the explained variance against the fit; a mechanism
   that explains less than the fit is partial, say which part.
6. **Closed form — last, under the numerology guard.** Only now compare constants with candidate expressions,
   with the look-elsewhere count (how many simple expressions fall within the tolerance) and a mechanism. A match
   without a mechanism is recorded as "coincidence, not claimed".
7. **Extremal / structural claims** ("object X maximises Q", "class Y never occurs") — reduce them to smaller
   statements (a local second-order sign near X, a sign of each correction term) and attack those; a reduction
   is progress even if the full claim stays open.

Every rung that fails is a result: record the excluded explanation in the register with the decisive number.

## Anti-fixation

- Budget each register entry: two attempts (agent runs or work blocks) without movement up the ladder ⇒ write
  down why, mark it "parked", and move to the next entry or back to the main work queue.
- Prefer the entry whose next step is cheapest, not the most interesting one.
- Do not let the register grow faster than it shrinks: a new entry needs field 3, or it does not go in.
- An explanation that appeared in a brief or in a user message is a hypothesis, not a premise — fact-check it
  (recompute quoted numbers, check algebraic identity of "alternative" forms, check definitions) before
  spending an agent on it.

## Worked example

Three-body period law, equal masses, L = 0. Observation: T* ≈ 1.5675·n_P + 1.091·n_R (n_P, n_R — two kinds of
syzygy triples), 0.66 % on one catalogue.
- Rung 1: out of sample (971 orbits) 1.14 % with fixed weights; refit gives different weights → real, but the
  weights are suspicious.
- Rung 3: T*/Ns against the fraction of R-steps is concave; the linear law was a secant. A block model
  T* = p₈·Ns + Σδ(L) transferred between catalogues without refit at ~0.1 %.
- Rung 2: block lengths L were quantised mod 3. With d_i = s_{i+1} − s_i (mod 3) an R-step is exactly a sign
  change of d — a three-line lemma (V3), explaining the quantisation and "L ≡ 0 ⇔ same close pair".
- Rung 4: on orbits with no R-steps T*/Ns = 1.5393 ± 0.0006 = figure-eight's period per syzygy.
- Rung 6: "1.57 ≈ π/2" (a brief's premise) died on rung 4 (55σ); 1638 simple closed forms did not match p₈.
- Rung 5: p₈ tracks the arc length per syzygy on the shape sphere (maximal for the eight) — partial mechanism.
- Register after the campaign: value of p₈, extremality of the eight, decay length λ ≈ 2.8, frequency of L ≡ 1 —
  each with its next step.
