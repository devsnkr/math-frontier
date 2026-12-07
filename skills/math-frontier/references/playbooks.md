# Playbooks by area

Concrete attack recipes. Pick the one matching the problem's flavour; each states what the verifier is,
which agents to spawn, and the failure mode specific to that area.

---

## Playbook 1 — Extremal combinatorics / graph theory

*Applies to:* "find the largest/smallest object with property P", Turán and Ramsey problems, packings,
codes, designs, and any conjecture asserting an inequality about combinatorial objects.

**This is the highest-yield playbook.** Every AI result that produced genuinely new mathematics is here.

1. **Scorer first.** `score(obj) -> float`, higher is better, fast, total, and *calibrated*: run it on
   the known extremal object and confirm it reproduces the published value. An uncalibrated scorer is
   the top source of false positives in this whole method.
2. **Try to refute before you try to prove.** Run the Computationalist on all small cases exhaustively.
   Conjectures in this area are refuted by explicit counterexamples far more often than they are proved,
   and a counterexample is a one-function-call verification. Wagner's results were all of this form.
3. **Encode as a sequence of decisions.** Build the object element by element (edge by edge, symbol by
   symbol). This makes local moves natural and gives the evolutionary harness something to mutate.
4. **Warm start from the record.** Before searching, get the best known object onto disk — McKay's
   extremal tables (`users.cecs.anu.edu.au/~bdm/data/`) cover most small extremal-graph problems — and
   load it in `seeds()`. Measured on ex(41; C4): cold start 127 edges, warm start 132. Searching from
   scratch for a downloadable object is the most expensive mistake available in this playbook.
5. **Run `evolve.py --islands 4 --exploit 0.5 --plateau-steps 50`.** Local phase: greedy repair (delete
   the element in the most violations) then greedy extension. The plateau setting matters here more than
   anywhere: extremal-graph objects are maximal under the constraint, so nearly every legal move ties,
   and strictly-improving acceptance freezes the walk on move one.
6. **Global phase — you do this, not the harness.** Read the archive of structurally distinct objects.
   Name the shared structure in words. Then *write it in deliberately*: if winners are near-bipartite,
   generate bipartite graphs with controlled perturbation rather than hoping mutation stumbles there.
   Check first that the local phase cannot already reach it — if it can, you will gain nothing.
7. **Lift to a theorem.** A construction for one n is a data point. A *parameterized family* whose score
   you can prove a formula for is a theorem. Always ask the Prover to attempt the general-n statement of
   whatever the Constructor found.

8. **Switch to an exact method to close a case.** Stochastic search establishes lower bounds; it can
   never prove optimality. Once the score plateaus, a SAT/ILP encoding with a certificate is what turns
   "best found" into "proved" — and an UNSAT certificate at one edge higher is a genuine V2 result.

*Failure mode:* the population collapses onto one motif and the plateau reads as convergence. Islands
plus `distinct_island_structures` in the run summary is the guard — watch the structure count, not the
scores, since islands tying on score while holding genuinely different objects is normal and fine.

*Tools:* pure Python is usually enough; networkx if available; SAT solvers (`pysat`, or cadical/kissat)
for exact small-case answers with certificates. Install one before starting an extremal campaign —
running out of solver at the plateau is a predictable and avoidable stall.

---

## Playbook 2 — Number theory

*Applies to:* prime distribution, Diophantine equations, arithmetic functions, L-functions, elliptic
curves.

1. **Compute, then OEIS.** Generate the sequence and search OEIS with `fmt=json`. A hit often reveals the
   problem is a known one in disguise, or connects it to machinery you weren't considering. This costs
   minutes and occasionally ends the campaign in step one.
2. **Check the barrier.** Anything about prime pairs or additive prime problems runs into the parity
   barrier. Anything with an ineffective constant probably has a Siegel zero behind it. See `barriers.md`.
3. **Heuristics before proofs.** Compute the Hardy–Littlewood / Cramér-style prediction and compare
   against data. A conjecture that disagrees with its own heuristic is either false or has a structural
   obstruction worth finding — this is a fast, cheap signal.
4. **Diophantine problems:** search for solutions with an efficient sieve first; the boundary between
   "no small solutions" and "provably no solutions" is where the work is. Descent, local-global
   obstructions (Brauer–Manin), and height bounds are the standard machinery — have the Reformulator
   check whether the problem admits a geometric restatement.
5. **Elliptic curves / L-functions:** PARI/GP and Sage do the heavy lifting (ranks, Sha, modular
   symbols). Install them; hand-rolling this in sympy is a waste of budget.

*Failure mode:* accepting numerical evidence as strong evidence. Number theory is full of statements
true for the first 10^k cases and false after. Always ask what the first potential counterexample scale
is; if the answer is "beyond any computation," numerics tell you nothing.

---

## Playbook 3 — PDE and analysis

*Applies to:* regularity, blow-up, singularity formation, spectral problems.

1. **Reduce to a self-similar / ansatz problem.** Blow-up questions become questions about self-similar
   profiles. This turns an infinite-dimensional problem into a finite-dimensional search, which is what
   makes it AI-tractable at all.
2. **Solve the profile equation to very high precision.** Precision is the deliverable, not the picture.
   The DeepMind unstable-singularity result mattered specifically because it reached near machine
   precision — that is the threshold at which a rigorous computer-assisted proof becomes possible.
   Report the residual and the achieved precision with every numerical claim.
3. **Then go rigorous.** Interval arithmetic (`mpmath` with interval types, or Arb/Sage) turns a
   high-precision numerical solution into a proof of existence in a neighbourhood. This is the step that
   converts numerics into mathematics; without it you have a picture.
4. **Check scaling and criticality first.** If the problem is supercritical, every energy-based argument
   is already excluded (see `barriers.md`). Establish criticality before choosing an approach.
5. **Sanity-check against conservation laws** at every step. A numerical solution violating a conserved
   quantity is a bug, and this catches most of them.

*Failure mode:* mistaking a numerical artifact for a singularity. Resolution studies (does the phenomenon
persist and converge under refinement?) are mandatory before recording anything above V0.

---

## Playbook 4 — Complexity theory

*Applies to:* lower bounds, separations, algorithm design with a proven guarantee.

1. **Barrier check is step zero.** Which of relativization / natural proofs / algebrization does the
   proposed approach evade, and how? If there is no answer, stop. This single check refutes the large
   majority of attempts.
2. **Work in a restricted model.** Monotone circuits, bounded depth, specific proof systems, communication
   complexity, streaming. These are where unconditional results are still obtainable.
3. **Small cases with SAT/ILP.** Exact answers for small parameters, with certificates — a SAT proof of
   optimality is a V2 result and can reveal the structure of the general case.
4. **Fine-grained instead of absolute.** Conditional lower bounds under SETH/3SUM/APSP are real results
   with real proofs, and they are within reach in a way that absolute separations are not.
5. **Proof complexity** is the most campaign-friendly corner: lower bounds for resolution, cutting planes,
   Nullstellensatz have concrete combinatorial content and small verifiable cases.

*Failure mode:* the argument proves a statement relative to every oracle. The Refuter's transplant test
(run it with an oracle) catches this immediately.

---

## Playbook 5 — Formalization campaign

*Applies to:* converting an informal proof — from the literature or from this campaign — into Lean 4.

1. **Check `google-deepmind/formal-conjectures` first.** If the statement is already there, you inherit a
   vetted formal statement and skip the riskiest step.
2. **Write and review the statement before proving.** The kernel certifies that you proved *what you
   wrote*. A subtly wrong statement that compiles is worse than nothing, and it is the standard failure.
   Show the statement to a human.
3. **Search mathlib before defining.** Reusing mathlib definitions is what makes the result meaningful
   and reusable; a private definition that happens to be equivalent is worth much less.
4. **Skeleton with `sorry`, then fill.** Keep it compiling at all times. Report the sorry count honestly.
5. **V4 requires zero sorries and a clean build.** Paste the build output into the ledger.

*Failure mode:* the concepts aren't in mathlib. That is a finding — record it; it tells the campaign the
problem is outside the closed world where formal methods currently work.

---

## Playbook 6 — Pattern discovery

*Applies to:* "is there a relationship between these two quantities?" — the knot-invariant setup.

1. **Generate a dataset** of objects with both quantities computed. Bigger is better; this is usually the
   bottleneck.
2. **Fit a model** — start with linear/symbolic regression, only then a small neural net. If a linear
   model on sensible features works, you have a candidate theorem already; a neural net that works but
   isn't interpretable has told you less.
3. **Saliency: which features matter?** This is the step that produced the Nature 2021 knot result — the
   model's attribution pointed at a specific invariant, and the humans then proved the relationship. The
   model's job is to point, not to conclude.
4. **Formulate the exact conjecture** from the salient features, and hand it to the Computationalist to
   test on held-out data, then to the Prover.
5. **The model is scaffolding.** The deliverable is the conjecture and its proof, and the final statement
   must not mention the model at all.

*Failure mode:* overfitting a pattern that holds only on the generated sample. Always hold out a
structurally different family, not a random split — random splits of a structured dataset leak.
