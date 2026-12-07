# Problem catalog — what to point the campaign at

Organized by realistic tractability, not by fame. The tier of a problem determines what a campaign
against it can honestly hope to produce.

**How to choose.** Ask three questions, in order:
1. Is there a **verifier** — a machine-checkable criterion for a candidate result? No verifier, no
   campaign.
2. Is the **next open case small**? "Prove it for all n" is not a target; "settle n=6" is.
3. Has anyone **swept the literature** recently? If not, Tier A is available and cheap.

A campaign on a Tier D problem should be reframed downward into Tier A–C sub-problems before agents are
spawned. That reframing is the Cartographer's job.

---

## Tier A — literature-resolvable (highest expected value, lowest cost)

Problems listed as open that may already be solved in obscure or non-English literature. Aletheia found
9 such among 700 Erdős problems; GPT-5 found ~10 more (and the mislabelling of those as original
solutions became "Erdősgate"). Nobody has systematically swept most problem lists.

**Sources:**
- **erdosproblems.com** — ~1000 problems, ~700 open, maintained by Thomas Bloom, with status tracking.
  The single best target list in existence for this kind of work. Many entries carry a difficulty note.
- **Open Problem Garden** (openproblemgarden.org) — graph theory, combinatorics.
- **The Kourovka Notebook** — group theory, unsolved problems, updated regularly.
- **Dynamical systems / ergodic theory problem lists**, **Arnold's Problems**.
- Problem sections of specialist journals, and "open problems" sections at the end of survey papers —
  underexploited, because they are not indexed as problem lists.

**Method:** Scout-heavy. Search arXiv + zbMATH + Crossref + Google Scholar in multiple phrasings and
across decades. Read the actual paper before declaring a match — a near-miss statement is the common
trap. Report as `KNOWN` with citation. Never as a solution.

**Realistic yield:** ~1–2% of a swept list, per the Aletheia numbers.

---

## Tier B — computational search and construction (where AI actually produces new mathematics)

Problems asking for an object with an extremal property. These have natural scorers, which is why every
real AI win in mathematics is in this tier.

- **Extremal graph theory** — Ramsey number bounds, Turán-type problems, spectral extremal problems,
  cage graphs, crossing numbers. Wagner refuted several published conjectures here with plain RL; RL
  approaches to Ramsey number constructions remain active.
- **Cap sets and progression-free sets** — FunSearch's dimension-8 improvement. Higher dimensions and
  variants remain open.
- **Sphere packing / kissing numbers** in dimensions where the answer is unknown (AlphaEvolve improved
  the d=11 lower bound 592 → 593; most dimensions outside 1, 2, 3, 4, 8, 24 are open).
- **Matrix multiplication tensor rank** for small formats — AlphaEvolve improved 14 targets; the exact
  rank of 3×3 multiplication is still open.
- **Packing / covering / tiling** — Erdős minimum overlap problem, Heilbronn triangle, circle packing in
  squares and triangles, chromatic number of the plane (known only to be 5, 6, or 7).
- **Combinatorial designs**, **error-correcting code bounds**, **finite geometry** configurations.
- **Autocorrelation and sequence problems** — low-autocorrelation binary sequences, Barker sequences,
  Costas arrays.

**Method:** L2 rung, `scripts/evolve.py`, Constructor agent. Write the scorer first and calibrate it
against a known record before searching.

**Realistic yield:** AlphaEvolve's numbers — ~75% rediscovery of the known record, ~20% improvement — on
a well-chosen problem with a good scorer.

---

## Tier C — formalizable and provable sub-problems

Statements small enough to prove and formalize, where the campaign's output is a V3/V4 result.

- **Special cases of open conjectures**: fix a parameter, restrict to a class, weaken the conclusion.
- **Collatz-type**: full Collatz is Tier D, but restricted classes (specific residue classes, bounded
  trajectories, the 3x+1 problem over other rings, verification bounds) are workable.
- **Erdős problems marked "easy" or "elementary"** — this is where GPT-5.2's genuine solutions landed;
  Tao's assessment was "lowest hanging fruit, solvable with standard techniques."
- **Formalizing existing informal proofs** — mathlib has a large list of wanted results, and the de
  Bruijn factor is now near 1. `google-deepmind/formal-conjectures` collects open conjectures already
  stated formally in Lean, which removes the statement-writing risk entirely and is the best possible
  starting point for a Formalizer-led campaign.
- **Making an ineffective bound effective**, or improving an explicit constant. Unglamorous, verifiable,
  publishable.

**Method:** Prover → Refuter → Formalizer chain. Statement discipline matters most here.

---

## Tier D — the Millennium Problems

Attack only through sub-problems. Listed with what a campaign can honestly target.

### 1. Riemann Hypothesis
*Status:* open. Verified for >10^13 zeros. Function field analogue proved (Weil, Deligne).
*Barriers:* see `barriers.md` — Davenport–Heilbronn test, absence of the geometric machinery over ℤ.
*Sub-targets:* zero-density estimates; explicit zero-free regions; RH-equivalent criteria (Nyman–Beurling,
Li, Robin's inequality, de Branges spaces); moment conjectures and their random-matrix predictions;
computational verification and its algorithmics.
*Verifier available:* yes, for the computational and explicit-constant sub-targets. No, for the main statement.

### 2. P vs NP
*Status:* open. Best general circuit lower bound ~5n. NEXP ⊄ ACC⁰ is the frontier.
*Barriers:* relativization, natural proofs, algebrization. All three, simultaneously.
*Sub-targets:* lower bounds for restricted circuit classes; proof complexity lower bounds for specific
systems; fine-grained complexity (SETH-conditional results); GCT's representation-theoretic obstructions;
concrete separations for small parameters.
*Verifier available:* yes for proof-complexity and small-parameter results (SAT solvers give certificates).

### 3. Navier–Stokes existence and smoothness
*Status:* open in 3D. Closest AI contribution: numerically-discovered unstable self-similar singularities
for related equations at near machine precision.
*Barriers:* supercriticality; Tao's averaged-equation blow-up rules out energy-plus-scaling arguments.
*Sub-targets:* self-similar solutions for Boussinesq/IPM/SQG; improved partial regularity beyond CKN;
conditional regularity criteria; rigorous computer-assisted proofs via interval arithmetic on candidates
found numerically; blow-up for modified equations.
*Verifier available:* yes — PDE residual, and interval arithmetic for the rigorous step. **This is the
Millennium problem with the most usable verifier and the most realistic AI entry point.**

### 4. Yang–Mills existence and mass gap
*Status:* open. Constructive QFT succeeded in 2D and 3D; 4D open.
*Barrier:* the problem is substantially one of *definition* — constructing the theory, not proving a
statement about a defined object. This is the weakest fit for AI methods of the seven.
*Sub-targets:* lattice gauge theory computations; rigorous results for simplified models; 3D constructions.

### 5. Birch–Swinnerton-Dyer
*Status:* open. Ranks 0 and 1 over ℚ known; positive proportion of curves known.
*Barrier:* no analogue of Heegner points for rank ≥ 2.
*Sub-targets:* computational verification for curve families; Sha computations; statistical results;
p-adic and Iwasawa-theoretic partial results.
*Verifier available:* yes, computationally — this is well-served by PARI/GP and Sage.

### 6. Hodge conjecture
*Status:* open. True for divisors; **false with integral coefficients** (Atiyah–Hirzebruch).
*Barrier:* the integral counterexamples; any argument proving the integral version is wrong.
*Sub-targets:* specific classes of varieties; abelian varieties; computational verification of Hodge
classes in explicit examples; the variational Hodge conjecture.

### 7. Poincaré conjecture — **solved** (Perelman, 2003)
Kept in the list as a calibration point: it took Ricci flow with surgery, built on Hamilton's twenty-year
program. That is the actual scale of a Millennium Problem solution. It is worth stating this to a user
who expects an agent swarm to produce one.

---

## Other famous open problems, by tractability

**Has a usable verifier (campaign-viable at Tier B/C):**
- Chromatic number of the plane (known ∈ {5,6,7}; the lower bound 5 came from a hand-built graph in 2018,
  computational search then shrank it — an ideal Constructor target)
- Ramsey number R(5,5) (known to be in [43,46]) and other small Ramsey numbers
- Union-closed sets conjecture (partial results, constant improved by AI-adjacent methods recently)
- Sofic groups / surjunctivity — specific finite checks
- Kissing numbers in dimensions 5–23
- Sendov's conjecture for specific degrees
- Erdős–Straus conjecture (computational for large ranges)

**No usable verifier (reframe before attacking):**
- Collatz (Tao: "almost certainly out of reach of current technology"; his 2019 almost-all result is the
  state of the art)
- Twin primes, Goldbach (parity barrier)
- Existence of odd perfect numbers (verified beyond 10^1500; a search is not a plan)
- abc conjecture (the Mochizuki situation is a sociological problem, not one a campaign can address)
