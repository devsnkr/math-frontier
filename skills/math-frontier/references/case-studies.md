# How AI has actually moved open mathematics

The evidence base for this skill. Read it before your first campaign — the method encoded in SKILL.md
is a distillation of these cases, and knowing *why* each one worked lets you adapt rather than follow
the recipe blindly.

Every case below is a real, checkable result. Where a case is contested, that is stated.

## Contents

1. [The wins](#the-wins)
2. [The instructive failure: Erdősgate](#the-instructive-failure-erdősgate)
3. [What the wins have in common](#what-the-wins-have-in-common)
4. [Tao's operating rules](#taos-operating-rules)
5. [The honest ceiling](#the-honest-ceiling)

---

## The wins

### FunSearch — cap set problem (DeepMind, Nature 625:468, Dec 2023)

**Result.** A new construction giving the largest known cap set in dimension 8, improving a lower bound
that had stood for 16 years; plus better online bin-packing heuristics.

**Method.** An LLM writes *programs* that generate constructions. An automatic evaluator scores each
program. The best programs go into a database organized by island; the LLM is prompted with a few of
them and asked to write a better one. Loop.

**Why it worked.** The search space was shifted from "objects" to "programs that build objects." Programs
are compact, composable, and human-readable — a mathematician can look at the winner and understand
*why* it works, which is what turned it into mathematics rather than a data point. The evaluator was
cheap and total.

**Transfer to this skill.** This is the L2 rung and `scripts/evolve.py`. If your problem can be phrased
as "find an object maximizing/violating P," you are in FunSearch territory.

### AlphaEvolve (DeepMind, arXiv:2506.13131, May 2025)

**Result.** 4×4 complex matrix multiplication in 48 scalar multiplications — the first improvement over
Strassen's approach for that case since 1969. Improvements on 14 matrix-multiplication targets. Applied
to 50+ open problems in analysis, combinatorics and geometry: **rediscovered the known best result in
~75% of cases, improved it in ~20%.** Notably: kissing number in 11 dimensions, lower bound 592 → 593;
a new upper bound for Erdős's minimum overlap problem.

**Method.** FunSearch generalized. Evolves entire codebases rather than single functions, uses an
ensemble of Gemini models, evaluates asynchronously in parallel, and — importantly — evolves *search
heuristics* rather than constructions directly: each evolved program is given a time budget and must
locally improve the previous best.

**Why the 75%/20% split matters.** That ratio is the realistic expectation for a well-run campaign on a
well-chosen problem. Three quarters of the time you will re-derive what is known. Plan for it; report
it honestly as `KNOWN`.

### AlphaProof + AlphaGeometry 2 (DeepMind, IMO 2024, Nature 2025)

**Result.** Silver-medal-level performance at the IMO; 4 of 6 problems solved with fully formal Lean
proofs.

**Method.** Neuro-symbolic. A language model proposes; the Lean kernel disposes. Trained by RL on
millions of auto-formalized problems, with the formal checker providing an unhackable reward signal.
AlphaGeometry pairs an LLM that proposes *auxiliary constructions* with a symbolic deduction engine that
computes the deductive closure — the LLM does the one creative step the symbolic engine cannot.

**The limitation the authors state.** These are "closed world" problems: every concept needed is already
formalized in mathlib. Research frontiers require defining new concepts, which this architecture does
not do. Keep this in mind before promising Lean-based progress on a genuinely novel statement.

**Transfer.** The LLM-proposes/symbolic-engine-verifies split is the shape of the Prover→Formalizer
chain, and the auxiliary-construction pattern is exactly what the Constructor agent does.

### Wagner — counterexamples in graph theory (arXiv:2104.14516, 2021)

**Result.** Refuted several published conjectures in graph theory and combinatorics by constructing
explicit counterexamples.

**Method.** Deep cross-entropy method. The graph is built edge by edge as a sequence of decisions; the
reward is the degree to which the conjectured inequality is violated. Plain RL, no LLM.

**Why it matters here.** Refutation is dramatically easier to verify than proof — a counterexample either
works or doesn't, and checking is a single function call. If a conjecture is false, this is the cheapest
possible way to find out. **Always ask the Refuter to look for a counterexample before committing the
Prover to a long proof attempt.**

**But cheap to check is not the same as checked.** Read the sentence above as an obligation, not a
reassurance. A campaign on ex(n;C4) took it as the latter: a counterexample to a degree-sum lemma was
produced, never re-verified, and the direction was closed. The counterexample was an arithmetic slip —
the claimed vertex's neighbour degrees summed to 46, not 47, and the lemma was tight rather than false.
The lemma later carried every new bound the campaign found. Cost: one phase, one direction, one
retraction.

So: the single function call is mandatory, and it runs in code that shares nothing with the code that
produced the counterexample. A refutation nobody re-checked is a `V0` assertion wearing the costume of a
`V2` result, and it is more dangerous than an unverified proof because it closes a door instead of
opening one.

### PatternBoost (Charton, Ellenberg, Wagner, Williamson, 2024)

**Result.** State-of-the-art or improved constructions across several extremal combinatorics problems.

**Method.** Alternate two phases. *Local:* a dumb classical local search (add/remove elements, repair
constraint violations, hill-climb the score). *Global:* train a small transformer on the best outputs of
the local phase; sample new candidates from it as seeds for the next local phase.

**The insight.** Local search is precise but gets stuck in a structural motif. A generative model
abstracts the *pattern* common to good solutions and can jump to a new motif, but produces objects that
violate constraints. Alternating them gives precision and creativity. The authors deliberately used a
weak local search and a tiny transformer to show the *alternation* is what does the work.

**Transfer.** This is `scripts/evolve.py` and Step 5 of the workflow. In our setting **you are the
transformer** — the global phase is you reading the top-k programs and articulating the shared pattern.
That is a strictly stronger global phase than a small transformer, and it is why you must not skip it.

### Aletheia — research agent on the Erdős database (Gemini Deep Think, 2025–26)

**Result, case 1.** Autonomously produced the mathematical content of a research paper: computed
eigenweights in the arithmetic Hirzebruch proportionality principle for all classical groups, after
autonomously noticing a connection to symmetric-group representation theory and pulling in Young
diagrams and Schur functors.

**Result, case 2.** Swept all ~700 problems marked "open" on erdosproblems.com. **Solved 4** (novel,
confirmed correct by human experts). **Located existing solutions for 9** buried in obscure or
non-English literature.

**Method.** Deep reasoning engine + inference-time scaling + a generate → verify → correct loop + live
search and browsing for literature checks at every step.

**The two lessons.**
- *Breadth beats depth.* Sweeping 700 problems found more than any single deep attack would have. Tao
  calls this "population studies rather than case studies" and identifies the "attention-starved long
  tail" as where AI currently wins.
- *Much of what is "open" is only unfound.* Literature retrieval is the highest-expected-value move
  available, and it is cheap. Hence Step 2 is mandatory.

### Discovery of unstable singularities in fluid equations (DeepMind + collaborators, 2025)

**Result.** New families of unstable self-similar singular solutions for several fluid equations
(Boussinesq, incompressible porous media), found numerically to near machine precision — precision high
enough to feed a computer-assisted proof.

**Method.** Physics-informed neural networks as a high-precision ansatz solver, with the PDE residual as
the objective, plus a search over the self-similarity exponent.

**Why it's here.** This is the closest anything has come to the Navier–Stokes Millennium Problem, and it
shows the shape of a legitimate attack on an analysis problem: **AI finds the object to high precision,
then rigorous interval arithmetic turns it into a proof.** The AI does not prove anything; it produces a
candidate precise enough that a computer-assisted proof becomes possible.

### Aristotle / formal Erdős resolutions (Harmonic, 2025–26)

**Result.** IMO gold-level formal performance; a fully machine-checked Lean resolution of Erdős
Problem #728, written up in arXiv:2601.07421.

**Why it's here.** It is the existence proof for the V4 rung: an open-problem resolution that arrives
with a Lean certificate attached, so there is nothing to peer-review about its correctness. This is the
standard to aim for whenever a claim is formalizable.

### GPT-5.2 on Erdős problems (2026)

**Result.** Original proofs of several previously-open Erdős problems, which Tao assessed as genuine —
while characterizing them as "the lowest hanging fruit": problems resolvable with standard techniques
rather than deep breakthroughs.

**Why it's here.** This is what current-generation model capability actually looks like on open problems:
real, novel, checkable, and shallow. Calibrate campaign expectations to this.

---

## The instructive failure: Erdősgate

October 2025. OpenAI researchers announced that GPT-5 had "found solutions to 10 previously unsolved
Erdős problems and made progress on 11 others." Thomas Bloom, who maintains erdosproblems.com, pointed
out that "open" on his site means *he* hadn't seen a paper solving it — and that what GPT-5 had done was
**find the papers**. No new proofs. Demis Hassabis called the episode "embarrassing"; the posts were
deleted.

**The underlying work was genuinely useful.** Finding a forgotten 1970s paper that settles a listed open
problem is a real contribution — it's exactly what Aletheia was credited for. The failure was purely one
of labelling.

**What this skill takes from it:**
- The `KNOWN` vs `NOVEL` distinction is enforced at the ledger level, not left to the write-up.
- The Scout is forbidden from asserting novelty; it can only report "no prior work found," which is a
  different claim.
- The Referee's talk test exists to catch exactly this class of error before it reaches the user.

---

## What the wins have in common

Five properties. A campaign missing any of them is unlikely to produce anything.

**1. A cheap, total, automatic verifier.** Lean kernel, scoring function, PDE residual, exhaustive check.
This is the single strongest predictor of success. No verifier → no signal → no progress, only fluency.

**2. Search over programs/structure, not over answers.** FunSearch, AlphaEvolve and PatternBoost all
search a space of *generators*. Generators are compact, mutable, and interpretable — and an interpretable
winner is what converts a computational result into mathematics.

**3. A neuro-symbolic split with a clean seam.** The model does the one step the symbolic system can't
(auxiliary construction, ansatz, pattern abstraction, choice of tactic); the symbolic system does
everything it can do reliably (deductive closure, verification, local optimization). Cases fail when
the model is asked to do the symbolic part.

**4. Diversity maintenance.** Islands in FunSearch/AlphaEvolve, multiple seeds in PatternBoost. Without
it, populations collapse onto one motif and the collapse is indistinguishable from convergence. In agent
terms: spawn Reformulators with *different assigned source domains*.

**5. A human holding the decomposition.** Every single case had a mathematician choosing the problem,
designing the score function, and judging the output. Tao's assessment of the weakness is precise: "it's
very easy to transform a problem into one that's harder … AI has not demonstrated any ability to be any
better than humans in this regard." Decomposition is Step 1, and it is orchestrator work.

---

## Tao's operating rules

Terence Tao is the most careful public documenter of AI-assisted mathematical practice. His rules are
adopted directly by this skill.

**The verifiability rule.** "I would caution against using AI tools without the ability to independently
verify their output." Mathematics is the safest domain for AI precisely because output is checkable —
that safety evaporates the moment you use it where you can't check.

**The talk test.** "If you would be unable to coherently present the output of the AI in a class
presentation and be able to answer questions about it without further AI assistance, it should not be
part of your workflow." This is the Referee's final gate.

**Red team over blue team.** There is a "stronger case for AI in 'red teaming' than 'blue teaming'" —
use it to critique your proofs rather than to write them. Hence the Refuter's veto and equal budget.

**Population studies over case studies.** Sweeping thousands of problems is a genuinely new capability
and is where results are actually appearing — in the "attention-starved long tail," not on the marquee
problems.

**Formalization is now cheap.** The de Bruijn factor (cost of formalizing relative to writing a proof)
fell from ~20× to near parity by mid-2026. So formalize: the objection that it isn't worth the effort no
longer holds. But note the residual risk — formalization certifies that the *formal statement* is proved,
not that the formal statement says what you meant. A human must read the statement.

**Favorable conditions for heavy automation.** Tao's five: the task is non-critical; the product is
stand-alone; the output is deterministic and sandboxed; it isn't replacing a skill you need; it isn't
competing with existing human effort. Campaign sub-tasks that meet all five can be automated
aggressively. Ones that don't need a human in the loop.

---

## The honest ceiling

As of this writing:

- **No Millennium Prize Problem has been moved by AI.** Not partially, not on a sub-case that the
  experts regard as central.
- The Navier–Stokes singularity work is the closest, and it produced *candidate objects*, not proofs.
- What AI reliably does: literature resolution, small-case computation, extremal constructions, bound
  improvements, counterexamples, formalization, and short proofs of shallow open problems.
- What AI does not do: define new concepts, build theories, or decompose a hard problem into the right
  pieces.

Say this to the user when they ask for a Millennium Problem. Then build them the campaign that attacks
the sub-problems, because that part is real and it works.
