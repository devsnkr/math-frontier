---
name: math-frontier
description: Run multi-agent research on open math problems, conjectures and bounds. Review literature, search for constructions and counterexamples, and grade evidence through adversarial review or Lean.
---

# Math Frontier

A campaign harness for attacking research-level mathematics with a team of agents.

It applies methods from AI-assisted mathematics research to tractable sub-problems, with explicit
verification and adversarial review before results are reported.

Read `references/case-studies.md` before your first campaign. It is the evidence base for everything
below: FunSearch on the cap set problem, AlphaEvolve on 50+ open problems, AlphaProof/AlphaGeometry,
Wagner's RL counterexamples, PatternBoost, Aletheia on the Erdős database, the GPT-5 "Erdősgate"
failure, and Tao's rules for AI-assisted research. Every design decision here traces to one of them.

## The three facts that shape everything

**1. The verifier is the whole game.** Every AI success on a real open problem had a cheap, automatic,
machine-checkable scorer: the Lean kernel, a Python function returning a number, a numerical residual,
an exhaustive check. Where a verifier existed, agents made progress. Where it didn't, they produced
fluent nonsense. So: *before choosing an approach, decide how a result on it would be checked.* If you
cannot answer that in one sentence, that approach is not ready to be worked on yet.

**2. The wins are in the long tail, not on the summit.** Aletheia solved 4 open Erdős problems and
located existing solutions for 9 more — the "open" status of many came from literature obscurity, not
difficulty. AlphaEvolve improved bounds on ~20% of 50 problems and rediscovered known results on 75%.
Nobody has moved a Millennium Problem. Treat the marquee problems as **generators of tractable
sub-problems**, not as targets. A campaign that returns "here are 6 sub-problems, we resolved 2 and
mapped the barriers on the rest" is a success. A campaign that returns "we proved RH" is a bug report.

**3. AI is a better red team than blue team.** Models are far stronger at finding the flaw in an
argument than at producing a sound one. So the refuter is not an afterthought — it has veto power, and
its budget matches the prover's.

## Workflow

Resolve the absolute path of this `SKILL.md` with the host's skill or file tools. In each shell
example, set `MATH_FRONTIER_DIR` to its containing directory and pass the resolved path to agents.
Write campaign files in the user's workspace, outside the installed skill. In a temporary session,
return the campaign files for download and ask for them when resuming.

Use separate agents when the host supports and authorizes delegation. Otherwise, perform the roles
as separate sequential passes, record the actual verification performed, and reserve V3 for a truly
independent adversarial review. If shell execution is unavailable, use the available file, search
and computation tools. Provide the campaign documents as text when files are unavailable, and
report any audit or verifier that could not be run.

### Step 0 — Set up the campaign

Ask the user for the problem if it isn't stated. Then:

```bash
python3 "$MATH_FRONTIER_DIR/scripts/new_campaign.py" "<problem name>"
```

Pass `--dir "<path>"` to place campaigns elsewhere. By default this creates `campaigns/<slug>/` with
`ledger.jsonl`, `PROBLEM.md`, `workspace/`, `REPORT.md`, and `HANDOFF.md`. Everything the campaign learns lives in the ledger; agents read it before starting and
write to it when they finish. That shared ledger is what lets agents advance each other instead of
working in parallel isolation.

**If the campaign directory already exists, you are resuming: read `HANDOFF.md` first, then
`ledger.py audit`.** Campaigns run for weeks across many sessions, and a session that starts by
re-deriving what three earlier ones established has already lost. `HANDOFF.md` is the entry point —
four sections: the problem, what is established, what failed *and why*, what to do next. `REPORT.md`
reports outward to a reader; `HANDOFF.md` resumes inward to the next session. Keep them separate and
keep `HANDOFF.md` current: its "what failed" section is the single most valuable thing the campaign
owns, because it is what stops the next wave from re-walking a dead path.

Check which verifiers are available and tell the user what's missing:

```bash
bash "$MATH_FRONTIER_DIR/scripts/setup_verifiers.sh" --check
```

Tier 0 (python3 + sympy) is enough to start. Lean 4 and SageMath unlock more; the script installs them
on request. See `references/verification.md`.

The optional stdio MCP servers give agents access to the ledger and to arXiv/OEIS/zbMATH/Crossref.
Offer to configure them when supported by the local client. See `references/mcp-setup.md`. Without them the agents
use the `scripts/ledger.py` CLI and the host’s literature search tools.

### Step 1 — Statement discipline

Write `PROBLEM.md` yourself before spawning anything. It must contain:

- the **precise statement**, with every quantifier explicit and every constant named
- the **exact success criterion** for this campaign ("improve the lower bound for n=11 past 593",
  "decide whether the k=4 case holds", "produce a Lean proof of Lemma 2.3")
- the **verifier**: one sentence on how a candidate result gets checked
- **what would falsify** a claimed result

Vague statements are the single largest source of wasted campaign budget. If the user's problem is
vague, sharpen it with them before spending agents on it. This step is human/orchestrator work — models
are notably bad at decomposing a hard problem into the right pieces, and this is where that happens.

### Step 2 — Reconnaissance (always, no exceptions)

Spawn the **Scout** and the **Cartographer** together, before any attack.

The Scout answers: what is the actual current record, who holds it, what has been tried, and — most
importantly — *has this already been solved somewhere obscure?* The GPT-5 Erdősgate episode is the
cautionary tale: a system announced ten "solutions" that were literature retrievals. That is still a
useful result, but only if reported as what it is. The Scout labels every finding `KNOWN` or `NOVEL`
and never guesses.

The Cartographer answers: what approaches exist, and which are **provably dead**? Read
`references/barriers.md`. Relativization, natural proofs and algebrization kill most P vs NP attacks;
the parity barrier limits sieve methods; there are analogous no-go results in nearly every area. An
approach that a barrier theorem excludes is not a long shot, it is a refuted one — the Cartographer
marks it `BARRIER` in the ledger and no other agent may spend budget there without explicitly
addressing the barrier.

The Cartographer's output is an **attack tree**: the main problem at the root, sub-problems below,
each leaf annotated with a verifier and a barrier status. This tree is the campaign's work queue.

### Step 3 — Choose the rung of the ladder

Never attack the root. Pick the highest-value leaf whose verifier is available. The ladder, in
increasing order of ambition and decreasing order of success rate:

| Rung | What it is | Verifier | Precedent |
|---|---|---|---|
| L0 | Literature resolution — is it already solved? | citation + reading | Aletheia: 9/700 Erdős |
| L1 | Pattern discovery — compute data, find structure | reproducible computation | knot invariants (Nature 2021) |
| L2 | Construction / counterexample search | scoring function | FunSearch, Wagner, PatternBoost |
| L3 | Sub-problem proof — special case, weaker hypothesis | refuter + peer agents | Aletheia's 4 Erdős solutions |
| L4 | Formalization of a claim | Lean kernel | AlphaProof, Aristotle |
| L5 | Full problem | none exists | never achieved |

L2 is where automated search has produced the most genuinely new mathematics, and it is the rung most
users underestimate. If the problem has *any* extremal, combinatorial, or "find an object with property
P" flavor, go to L2 and run the evolutionary harness (Step 4). L5 is listed for honesty; if the user
insists on it, do it as a *structured failure*: attempt, refute, and report exactly which step broke
and what would have to be true for it to work. That report has real value; a fake proof has negative
value.

### Step 4 — Attack

Spawn the working agents. Full role definitions and ready-to-use prompts are in `references/agents.md`
— read it when you spawn, and pass each agent its section verbatim plus the campaign context.

The core roster:

- **Reformulator** — the "look at it from another angle" agent. Its job is cross-domain translation:
  restate the problem in the language of a different field and check whether that field has machinery
  the original doesn't. Most of the real conceptual wins came from exactly this move. Spawn 2–4 in
  parallel with *different assigned source domains* so they don't converge on the same reframing.
- **Constructor** — builds objects and, more importantly, builds *programs that build objects*. This
  is the FunSearch insight: search the space of construction heuristics, not the space of answers.
  Uses `scripts/evolve.py`.
- **Computationalist** — small cases, brute force, numerics, data for the pattern hunt.
- **Prover** — attempts sub-lemmas. Must state its proof in checkable steps; a proof it cannot break
  into independently verifiable steps is not accepted.
- **Refuter** — red team. Attacks every `CLAIM` in the ledger. Budget ≥ Prover's.
- **Formalizer** — Lean 4 / mathlib. Invoked once a claim survives the Refuter.
- **Referee** — the gate. Assigns evidence levels, applies the talk test, writes the report.

**Dispatch rules that matter:**

Spawn in parallel only agents that don't need each other's output. Reformulators, Constructors and
Computationalists parallelize well; Prover→Refuter→Formalizer is a chain.

**Budget is a first-class constraint, and the default is narrow.** Most users run this on a
subscription with a rolling session limit, not on metered API credit. Three to five concurrent agents
is the working width; more than that and a single wave can exhaust the window before anything reports,
killing every agent at once with `429 rate_limit` and leaving nothing in the ledger. Route by role —
`references/agents.md` has the table. In Claude, use Haiku for retrieval, Sonnet for scripting, and
Opus where rigor or a creative leap is load-bearing. On other hosts, choose equivalent model tiers
if available and respect the host’s concurrency limit. **For retrieval, prefer one agent over N batches to N
agents over one batch each**: same tokens, but it degrades gracefully — a budget that runs out halfway
leaves half the results instead of none. Before any wave wider than five agents, or with more than two
agents on the strongest available tier at once, describe the budget impact and let the user pick the width.

Every agent's prompt must include: the ledger's current `DEADEND` and `BARRIER` entries. This is
non-negotiable — it is the mechanism that stops five agents from independently rediscovering the same
dead end, and it is why dead ends are recorded as first-class results rather than discarded.

When an agent finishes, append its findings to the ledger *before* spawning the next wave, so the next
wave inherits them.

### Step 4a — When an agent *doesn't* finish

Agents die. They hit a session limit, exhaust a budget, or get killed mid-write. Over a long campaign
this is routine, not exceptional, and it is the largest source of silently lost work — larger than any
mathematical error.

The failure is specific: an agent leaves half-built code on disk, nobody records that it is half-built,
and the direction gets filed as *unexplored*. A later wave then either redoes it from scratch or, worse,
reads the artifact as finished and trusts it.

**Whenever an agent is killed, times out, or returns without a completed deliverable, write an
`UNFINISHED` entry before doing anything else:**

```bash
python3 "$MATH_FRONTIER_DIR/scripts/ledger.py" add --campaign . --type UNFINISHED \
  --statement "<what was being built, and how far it got>" \
  --evidence  "<files on disk; what is missing; what it must NOT be mistaken for>" \
  --artifacts "<paths>"
```

The evidence field must answer three things: what exists, what is missing, and what the artifact must
not be mistaken for. "Stage A works, Stage B is written but never called from `main` — the direction is
*half-built*, not unexplored" is a good entry; "agent died" is not.

`UNFINISHED` entries appear in the context block every future agent receives, in their own section,
above open threads. That is the point of the type.

**Before opening any direction, read the code that already exists for it.** A direction recorded as
untouched may have a dead function sitting in it. This costs one file read and has repeatedly saved a
whole night's work.

### Step 5 — The evolutionary loop (for L2 problems)

`scripts/evolve.py` implements the local-search ⟷ global-abstraction cycle shared by FunSearch,
PatternBoost and AlphaEvolve. You supply two things:

1. `score(obj) -> float` — the verifier, as Python. Must be fast and total.
2. one or more `build(N, rng)` heuristics — *programs* that construct candidates, not objects.

The harness runs the local phase (mutate, hill-climb, repair, score) and archives the best
**structurally distinct** objects it saw. You — the model — run the global phase: read the archive,
abstract the pattern the winners share, and write a new generation of heuristics that build that
pattern deliberately. That alternation is the entire method. Do not skip the abstraction step and just
turn up `--rounds`; the abstraction is where the model earns its keep.

Four flags carry most of the value:

- `--param N=31` — parameterise the spec through `configure(**kw)` instead of editing it between runs.
  A spec that caches anything derived from N must rebuild it there.
- **`seeds()` in the spec — warm start from the literature's best known object.** This is AlphaEvolve's
  central mechanic: improve the *previous best* rather than search from scratch. Measured on
  ex(41; C4), a cold start reached 127 edges while a warm start held the record at 132 — the cold run
  spent its whole budget rediscovering something worse than what was already downloadable. If the
  record object exists on disk, always seed from it.
- `--exploit 0.5` — probability of restarting a climb from the island's incumbent rather than a fresh
  build. Raise it when good objects come from sustained refinement rather than lucky construction.
- `--plateau-steps 50` — how many equal-scoring lateral moves a climb may take. Strictly-improving
  acceptance freezes immediately on problems whose objects are *maximal* under the constraint (every
  packing, covering and extremal-graph problem), because nearly every legal move ties.

Run with `--islands 4` to preserve diversity, and watch `distinct_island_structures`: if it drops to 1
the islands share a single motif, and the plateau is collapse rather than convergence.

**Before building a global-phase insight in deliberately, ask whether the local phase can already reach
that structure on its own.** If it can, the insight will produce exactly zero gain — this is the most
common way a *correct* abstraction wastes a cycle.

### Step 5b — Explain what is not yet explained

Once a pattern is at V1 (a fitted law, a recurring constant, a quantisation, an always-extremal object), the
campaign's job becomes telling deep from mundane from coincidental — without getting stuck. Keep a short
**"Not explained" register** in `HANDOFF.md` (observation · already excluded · next testable step) and climb the
**explanation ladder** in `references/explaining.md`: is it real (pre-registered out-of-sample test) → is it forced
by the encoding (often a few-line lemma) → is a drifting constant a secant of a curve → isolate each constant on the
sub-population where it acts alone → mechanism with explained variance → closed form last, under the numerology
guard → reduce extremal claims to local signs. Two attempts without progress on an entry ⇒ park it with the reason
and move on. Spawn the **Interpreter** role for this work.

### Step 6 — Grade and report

**Before grading anything, run the phase-close gate:**

```bash
python3 "$MATH_FRONTIER_DIR/scripts/ledger.py" audit --campaign .
```

It exits non-zero and lists four kinds of debt: claims that no Refuter ever attacked, half-built work,
refutations nobody independently checked, and entries graded above V0 with an empty evidence field.
**A phase does not close while the audit is dirty.** Each item is either resolved or explicitly deferred
in writing with a reason — deferring is allowed, forgetting is not.

This exists because the alternative was observed: in the ex(n;C4) campaign a set of stronger upper
bounds sat in the ledger at V0, correctly labelled "not yet seen by a Refuter", for an entire phase.
Nothing was overclaimed — the labelling held — but a real result went unverified for weeks because the
label was the only thing making it visible, and labels do not interrupt anyone. The audit does.

Every claim gets an evidence level from the Referee. Nothing may be reported above the level it
actually reached:

- **V0** — heuristic, plausible, unverified. Default for anything a model just asserted.
- **V1** — checked numerically or on small cases.
- **V2** — exhaustively verified over a stated finite range, or SAT/ILP certificate produced.
- **V3** — proof survived an independent Refuter agent that had the explicit goal of breaking it.
- **V4** — machine-checked in Lean against a statement a human confirmed matches intent.
- **KNOWN** — true, but already in the literature. Cite it. This is a legitimate and common outcome.

The **talk test** (Tao's rule) is the Referee's final gate: could you give a clear expert-level talk on
this result and answer questions without further AI assistance? If not, it ships at V0 regardless of how
convincing the write-up reads.

Write `REPORT.md` in the user’s language. Translate the headings below as needed:

```
# Кампания: <problem>
## Что установлено   (claims with V-levels, most solid first)
## Что опровергнуто  (dead ends and refuted approaches — with the reason, this is real output)
## Барьеры           (no-go results that constrain future attempts)
## Открытые нити     (what to try next, with estimated tractability)
## Верификация       (what was checked how; what remains unchecked)
## Литература        (real citations only — arXiv IDs, DOIs; never invent one)
```

**Anything that leaves the campaign gets a separate pass.** A letter to a researcher, an OEIS
submission, a preprint, an issue on someone's repository — these are not covered by the V-levels,
because the V-levels grade mathematics and these fail on everything else. Before anything is sent, the
Referee checks: does every claim in it carry the level it actually reached; is the author named on each
attachment; do the attachments say what the covering text says they say; is the sender's identity
consistent across them; is AI assistance disclosed accurately — describing *what* it did rather than
apologising for it.

Observed failure: two PDFs were prepared for a world expert in the field with `\author{}` empty. The
mathematics in them had been verified three ways. Nobody had looked at the title page.

Lead with the strongest verified result, not the most ambitious claim. If the campaign produced nothing
above V1, say so in the first line. A campaign that honestly reports "no progress, here is why and here
are the three barriers we mapped" is a good campaign.

## Hard rules

These exist because violating them is how AI-assisted mathematics goes wrong:

- **Never present an unverified claim as a result.** Attach the V-level to every claim, in every
  message to the user, including casual summaries.
- **Never invent a citation.** Every reference must come from an actual lookup (arXiv API, zbMATH,
  Crossref) with an ID that resolves. A plausible-looking fabricated reference is worse than none.
- **Never report a literature find as an original solution.** Label it `KNOWN` and cite it.
- **A proof no agent tried to break is not a proof.** V3 requires an adversarial pass that failed.
- **A refutation is a claim, and gets checked exactly as hard.** A counterexample must be re-verified by
  code that shares nothing with the code that found it, before the direction it kills is closed. The
  asymmetry is brutal: a bad proof wastes the effort spent reading it, a bad refutation deletes an entire
  direction and nobody goes back to look. In the ex(n;C4) campaign a lemma was declared refuted on a
  counterexample that was a plain arithmetic error; the direction stayed shut for a full phase, and the
  lemma — once recovered — turned out to carry every new bound the campaign produced. *Verifying a
  refutation is cheap. That is the argument for doing it, not for skipping it.*
- **A verifier must report its sample size, and zero is a failure.** "0 violations" is not evidence
  until you know how many objects were examined. Nine checking scripts in one campaign hard-coded an
  absolute path to the campaign directory; after the directory moved they globbed nothing, processed
  zero graphs, and printed `violations: 0` — for months. The conclusions happened to be right, so
  nothing looked wrong. Print `checked: N` next to every violation count, treat `N = 0` as a crash, and
  never hard-code an absolute path in verification code — derive it from the script's own location.
- **Record dead ends.** They are the campaign's most reusable output.
- **Don't inflate.** If the user asks whether you solved the Riemann Hypothesis, the answer is no.
- **Fact-check a brief before you dispatch it.** A brief written by the user or by an earlier agent carries
  premises ("coefficient ≈ π/2 to 0.05 %", "form B is better than form A", "event X is a two-body encounter").
  Check every premise that a minute of computation can check *before* spawning anyone: recompute the quoted
  numbers, test whether two "alternative" formulas are algebraically identical, check that the definitions the
  hypotheses rely on match the ones in the ledger. Observed: a brief arrived with a wrong accuracy (0.21 %, not
  0.05 %), an "alternative law" identical to the original, and the physical roles of two event types swapped —
  each would have sent an agent to test the wrong thing.
- **Numerology guard.** A claim "fitted constant ≈ nice closed form" is V0 until tested where the model predicts
  that constant *in isolation* (the sub-population where the other terms vanish), with the spread there
  reported. Also state the look-elsewhere count: how many simple expressions (π·rationals, √small integers,
  small fractions) fall within the same tolerance. Observed: "1.57 ≈ π/2" for a period law died on the
  pure-roll sub-population (1.5393 ± 0.0006, 55σ away) — the fitted 1.57 was a secant artefact, and the real
  constant was the figure-eight's period per syzygy. Use the **Interpreter** role (`references/agents.md`) for
  physical-meaning questions; it carries this guard in its prompt.

## Bundled resources

Read these when the workflow points at them; don't load them all upfront.

- `references/case-studies.md` — how AI actually moved open problems, with citations. **Read first.**
- `references/agents.md` — the agent roster, with copy-paste prompts for each role.
- `references/playbooks.md` — per-area attack recipes (combinatorics, number theory, PDE, complexity).
- `references/barriers.md` — known no-go theorems; consult before committing to an approach.
- `references/explaining.md` — the "not explained" register, the explanation ladder, anti-fixation rules (Step 5b).
- `references/problem-catalog.md` — the Millennium 7, plus tiers of realistically attackable targets.
- `references/verification.md` — the verifier stack, install instructions, what each tier can check.
- `references/mcp-setup.md` — installing and wiring the three bundled MCP servers.
- `scripts/new_campaign.py` — scaffold a campaign (creates `HANDOFF.md`, the resume point).
- `scripts/ledger.py` — read/write the research ledger; `audit` is the phase-close gate.
- `scripts/evolve.py` — the local-search ⟷ abstraction harness for L2 problems.
- `scripts/setup_verifiers.sh` — check for / install Lean, Sage, PARI.
- `assets/example/` — a working spec + heuristics for `evolve.py`. The answer is known
  (Mantel's bound), so it doubles as the calibration test for a new environment.
- `mcp/` — three MCP servers: `ledger`, `lit`, `verify`.
