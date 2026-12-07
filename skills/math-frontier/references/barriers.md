# Barriers — approaches that are provably dead

Consult this before committing budget to an approach. A barrier theorem is not "this looks hard"; it is
a proof that a whole class of techniques *cannot* work. An attack that ignores a barrier is not
ambitious, it is refuted before it starts.

The Cartographer marks affected branches `BARRIER` in the ledger, and no agent may work such a branch
without first stating explicitly how it evades the barrier.

Two things worth internalizing: (1) barriers are the main reason the marquee problems have resisted
decades of expert effort — the easy routes aren't merely unexplored, they're closed; (2) every serious
attack that remains must be *non-relativizing*, *non-natural*, or otherwise barrier-evading, and saying
which is the first question to ask of any proposed approach.

---

## Complexity theory (P vs NP, circuit lower bounds)

**Relativization** (Baker–Gill–Solovay 1975). There exist oracles A, B with P^A = NP^A and P^B ≠ NP^B.
Any proof technique that stays valid when all machines are given the same oracle therefore cannot settle
P vs NP. This kills essentially all straightforward diagonalization and simulation arguments.
*Evasion test:* does the argument use the actual finite description of the machine/circuit, in a way
that breaks when an oracle is added?

**Natural proofs** (Razborov–Rudich 1994). A combinatorial property that is (a) *constructive* —
computable in time poly(2^n) from the truth table — and (b) *large* — held by a constant fraction of all
functions — cannot separate P/poly from NP, if strong pseudorandom generators exist (which follows from
standard hardness assumptions like subexponentially hard factoring). Most known circuit lower bound
techniques are natural in this sense.
*Evasion test:* is the property used to distinguish easy from hard functions rare, or non-constructive?
GCT (geometric complexity theory) aims at non-naturalness via representation-theoretic obstructions.

**Algebrization** (Aaronson–Wigderson 2008). Extends relativization to algebraic oracle extensions,
and shows that the arithmetization techniques that *did* beat relativization (IP = PSPACE, MIP = NEXP)
still cannot settle P vs NP.
*Evasion test:* the technique must fail to algebrize — currently a very short list.

**Practical consequence.** Any "proof" of P ≠ NP that is a counting argument, a diagonalization, or a
generic circuit-complexity measure is wrong, and can usually be refuted by asking which of the three
barriers it violates. Point the Refuter at this first.

**Also relevant:** unconditional lower bounds against general circuits are stuck at ~5n; against
constant-depth circuits with mod gates (ACC⁰) the best is Williams' NEXP ⊄ ACC⁰ (2011) — the frontier is
much further from P vs NP than popular accounts suggest.

---

## Analytic number theory (Riemann Hypothesis, prime gaps, Goldbach, twin primes)

**The parity barrier** (Selberg). Sieve methods alone cannot distinguish numbers with an even number of
prime factors from those with an odd number. Consequence: no pure sieve argument can prove there are
infinitely many twin primes, or prove Goldbach. Bounded gaps (Zhang, Maynard–Tao) work by combining
sieves with equidistribution results — they do not break the barrier, they route around it, and they
provably cannot reach gap 2 by these means alone.
*Evasion test:* does the argument input equidistribution information (Bombieri–Vinogradov, Elliott–
Halberstam) beyond what sieve axioms supply?

**Siegel zeros / ineffectivity.** Many results in this area are ineffective — they prove a constant
exists without letting you compute it — because of the possible existence of Siegel zeros. A claimed
effective version of an ineffective theorem is a red flag; it usually means the author quietly assumed
no Siegel zeros.

**RH specifically.** Every "elementary" or "short" proof announced is wrong; the density of failed
attempts here is the highest of any problem in mathematics. Known constraints on any correct proof:
- It must not prove RH for L-functions where the analogue is *false* (there are Dirichlet-series-like
  objects with functional equation and Euler product whose zeros are off the line — the Davenport–Heilbronn
  function is the standard test case). **Any proposed proof of RH should be run against Davenport–Heilbronn
  immediately.** If the argument also applies there, it is wrong. This is the single most efficient
  refutation test in the area and the Refuter should use it as a matter of routine.
- The function field analogue (Weil, Deligne) is proved, and its proof uses algebraic geometry over
  finite fields with no known number-field counterpart. The absence of a "field with one element" is the
  standard statement of the obstruction.
- Verified computationally for the first >10^13 zeros. A counterexample search is not a realistic plan.
*Realistic sub-targets instead:* zero-density estimates, explicit bounds on zero-free regions,
RH-equivalent reformulations (Nyman–Beurling, Li's criterion, de Branges), moments of ζ, and
verification-adjacent computation.

---

## Set theory and logic

**Independence.** The Continuum Hypothesis is independent of ZFC (Gödel + Cohen). Whitehead's problem,
Suslin's hypothesis, and many others likewise. Before attacking a set-theoretic statement, check whether
it is known independent, or known to be independent-if-consistent.
*Consequence:* "no proof found" in these areas may mean "no proof exists." A campaign should check the
independence literature in Step 2.

**Gödelian limits on concrete statements.** Statements like Goodstein's theorem or the Paris–Harrington
principle are true but unprovable in PA. If a combinatorial statement has extremely fast-growing
functions in it, consider whether it is provable in the ambient theory at all.

---

## PDE and analysis (Navier–Stokes)

**No general barrier theorem**, but hard structural obstructions:

- **Supercriticality.** In 3D, the natural energy is supercritical with respect to the scaling symmetry:
  the conserved quantity controls a weaker norm than the one needed to prevent blow-up, and the gap
  grows as you zoom in. Every known global-regularity technique fails on this, and Tao's 2016 result —
  finite-time blow-up for an *averaged* Navier–Stokes equation with the same energy identity and scaling
  — shows that no argument using only energy conservation and scaling can prove global regularity. This
  is the closest thing to a natural-proofs barrier in analysis.
  *Evasion test:* does the argument use structure specific to the true nonlinearity, beyond the energy
  identity and scaling?
- **2D is solved, 3D is not**, and the reason is precisely the supercriticality above — so any argument
  that "works the same in 2D and 3D" is not seeing the difficulty.
- Known: local existence, global weak solutions (Leray–Hopf, non-unique in general), partial regularity
  (Caffarelli–Kohn–Nirenberg: the singular set has parabolic Hausdorff dimension ≤ 1), conditional
  regularity (Beale–Kato–Majda, Ladyzhenskaya–Prodi–Serrin criteria).
- Non-uniqueness of weak solutions via convex integration (Buckmaster–Vicol and successors) — this is
  the most active machinery and shows the weak-solution framework alone cannot give uniqueness.

*Realistic sub-targets:* self-similar blow-up for related equations (this is where the PINN work landed),
improved partial-regularity bounds, conditional criteria, and rigorous computer-assisted proofs for
model equations. The Boussinesq / IPM route is where AI has actually contributed.

---

## Algebraic geometry and arithmetic (Hodge, BSD)

**Hodge conjecture.** Known for divisors (Lefschetz (1,1)), abelian varieties in low dimension, and
various special cases. The integral Hodge conjecture is **false** (Atiyah–Hirzebruch counterexamples,
1962) — so any approach that would prove the integral statement is wrong; the rational coefficients are
essential and the reason they're essential is a genuine obstruction, not a technicality. Related: the
generalized Hodge conjecture as originally stated by Hodge is false (Grothendieck's correction).
*Consequence:* the Refuter should check whether a proposed argument would also prove the integral
version. If it would, it is wrong.

**BSD.** Known: rank 0 and rank 1 cases over ℚ (Gross–Zagier, Kolyvagin, and later work), plus results
for a positive proportion of curves (Bhargava–Shankar and successors). The barrier for rank ≥ 2 is the
absence of any construction analogous to Heegner points supplying rational points of higher rank; this
is a structural gap in the available machinery, not a computational limitation.
*Realistic sub-targets:* computational verification for specific curves, Sha computations, statistical
results over families.

**Yang–Mills existence and mass gap.** Requires constructing a quantum field theory that does not
currently exist mathematically — constructive QFT succeeded in dimensions 2 and 3, and the 4D case is
open. The obstruction is that the problem is partly one of *definition*, which is precisely what AI
systems are worst at.

---

## Cross-cutting refutation tests

The Refuter should run these against any claimed proof of a famous conjecture, in this order — they are
cheap and they catch most attempts:

1. **Does it prove too much?** Run the argument on a nearby statement known to be false. RH → apply to
   Davenport–Heilbronn. Hodge → apply to the integral version. P≠NP → apply relative to an oracle.
   Twin primes by sieve → check whether it would also prove a parity-violating statement. If the
   argument survives the transplant, it is wrong.
2. **Which barrier does it evade, and how?** If the author cannot answer, it does not evade one.
3. **Where does it use the hypothesis?** A correct proof of a hard theorem uses every hypothesis
   essentially. Find the place where 3D differs from 2D, where NP differs from P^A, where rational
   differs from integral. If there is no such place, the proof is not seeing the problem.
4. **Is the hard step a citation?** Attempts frequently route the entire difficulty into a cited lemma
   that does not say what is claimed. Retrieve and read the cited statement.
5. **What is the numerical consequence?** Derive a concrete number the claim implies and check it
   against known computations. Contradiction with the computed zeros of ζ, or with a known extremal
   graph, ends it immediately.
