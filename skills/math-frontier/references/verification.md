# The verification stack

The verifier is the single strongest predictor of whether a campaign produces anything. Every AI result
on a real open problem had one; every failure had an agent reasoning fluently with nothing checking it.

Check what you have before promising anything:

```bash
# MATH_FRONTIER_DIR points to the installed skill directory.
bash "$MATH_FRONTIER_DIR/scripts/setup_verifiers.sh" --check
```

Missing tools cap the evidence levels the campaign can reach. That is a reason to **report a lower
level**, never a reason to assert an unverified result.

---

## What each level requires

| Level | Meaning | Needs |
|---|---|---|
| V0 | asserted, plausible, unverified | nothing — this is the default |
| V1 | checked numerically / on small cases | python3 + sympy |
| V2 | exhaustive over a stated range, or certificate | python3, SAT solver, interval arithmetic |
| V3 | survived an adversarial refutation pass | **no tooling** — an agent, and the will to attack |
| V4 | machine-checked | Lean 4 + mathlib |
| KNOWN | already in the literature | a retrieved citation |

V3 is free and is the level most campaigns should be reaching. It costs one Refuter agent. If a
campaign reports a V0 claim as a result when a V3 pass was affordable, that is a process failure, not a
tooling limitation.

---

## Tier 0 — Python + SymPy (always available)

Covers the majority of practical verification:

- exhaustive checks over finite ranges (**state the range** — "verified for n ≤ 34" is a result,
  "verified for small n" is not)
- symbolic identity verification (`sympy.simplify(lhs - rhs) == 0`)
- counterexample search
- high-precision numerics via `mpmath` (arbitrary precision, and interval arithmetic via `mpmath.iv`)
- graph computations via `networkx`
- exact optimality with certificates via `python-sat` — a SAT/UNSAT certificate is a V2 result

```python
from mpmath import mp, mpf, iv
mp.dps = 50               # 50 decimal digits
iv.dps = 30               # interval arithmetic: rigorous enclosures, not just precision
```

Interval arithmetic is what converts a numerical result into a proof: if the interval enclosing a
quantity lies strictly inside a region, the containment is proved, not observed. This is the step that
turns high-precision PDE numerics into a rigorous statement.

**SymPy's limits.** `simplify` returning nonzero means "sympy could not show these are equal," not "they
are unequal." Never record a refutation on that basis. Series expansions, special functions, and
non-elementary integrals are where it quietly gives up.

## Tier 1 — Lean 4 + mathlib (evidence level V4)

```bash
bash "$MATH_FRONTIER_DIR/scripts/setup_verifiers.sh" --install-lean
```

Installs `elan`, creates a project at `~/math-frontier-lean` with mathlib, and pulls the build cache.
Several GB; 10–30 minutes on a first run. After it finishes, export:

```bash
export MATH_LEAN_PROJECT="$HOME/math-frontier-lean"
export PATH="$HOME/.elan/bin:$PATH"
```

**The one thing that goes wrong.** The kernel certifies that you proved *the statement you wrote*. A
subtly wrong formal statement that compiles is worse than no formalization, because it carries the
authority of a machine check. So: write the statement, show it to a human, *then* prove it.

**What Lean is good for here:** finite combinatorial statements, inequality chains, number-theoretic
identities, anything already expressible in mathlib's vocabulary. **What it is bad for:** research
statements requiring concepts mathlib does not have. If the concepts are missing, record that as a
finding — it tells you the problem sits outside the closed world where formal methods currently work.

Useful: `google-deepmind/formal-conjectures` is a Lean repository of open conjectures already stated
formally. If your target is there, you inherit a vetted statement and skip the riskiest step entirely.

## Tier 2 — SageMath / PARI/GP

```bash
bash "$MATH_FRONTIER_DIR/scripts/setup_verifiers.sh" --install-pari   # small, fast
bash "$MATH_FRONTIER_DIR/scripts/setup_verifiers.sh" --install-sage   # multi-GB
```

PARI/GP is small and worth installing for any number-theoretic campaign: zeta zeros, class numbers,
factorization, elliptic curves, arbitrary precision. Sage subsumes it and adds modular forms, algebraic
geometry, lattices, coding theory, and Sha computations for BSD-adjacent work.

If your campaign is in number theory, install PARI at minimum. Hand-rolling elliptic curve arithmetic in
sympy is a waste of campaign budget.

---

## Calibrating a scorer

For L2 (construction) campaigns the scorer *is* the verifier, and a buggy scorer that flatters
candidates is the most common false positive in this entire method. Before searching:

1. Run the scorer on the **published record object**. It must reproduce the published value exactly.
2. Run it on a **known-invalid object**. It must reject or heavily penalize.
3. Check it is **total** — no exceptions, no infinities, on any input the mutation operator can produce.
4. After a candidate beats the record, verify it with a **second checker written from the problem
   statement**, not from the scorer. Two implementations of the same misunderstanding agree with each
   other.

The example spec at `assets/example/spec_triangle_free.py` is a working calibration test: the answer
(Mantel's bound, `floor(N²/4)`) is known, so a correct scorer plus a working local phase must reach it.
Run it once when setting up a new environment:

```bash
python3 "$MATH_FRONTIER_DIR/scripts/evolve.py" \
  --spec "$MATH_FRONTIER_DIR/assets/example/spec_triangle_free.py" \
  --heuristics "$MATH_FRONTIER_DIR/assets/example/heuristics" \
  --islands 3 --rounds 40 --out /tmp/evolve_check
```

It should report `matched_known`. If it doesn't, fix the harness before pointing it at anything open.
