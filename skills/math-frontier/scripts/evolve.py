#!/usr/bin/env python3
"""Local-search <-> global-abstraction harness for construction problems (rung L2).

This is the mechanical half of the method behind FunSearch, PatternBoost and AlphaEvolve.
It runs the LOCAL phase: take heuristic programs, generate candidates, hill-climb them
with mutation and repair, score them, keep the best, maintain islands for diversity, and
archive the best STRUCTURALLY DISTINCT objects it saw.

It deliberately does NOT run the global phase. That is the model's job: read the archived
objects, name the structural pattern they share, and write a new generation of heuristics
that build that pattern in on purpose. In the original systems the global phase was a
small transformer or an LLM prompt; here it is you, which is a strictly stronger global
phase — and skipping it reduces this to blind random search, which does not work.

Usage
-----
    evolve.py --spec myproblem.py --heuristics ./heuristics --out ./results \\
              --islands 4 --rounds 200 --param N=31 --exploit 0.5

Spec contract
-------------
REQUIRED:
    N            : int                      # problem size (override with --param N=...)
    score(obj)   -> float                   # higher is better; fast and TOTAL
    mutate(obj, rng) -> obj                 # one small random change; MUST NOT mutate
                                            # its argument in place — the incumbent is
                                            # passed by reference and would be corrupted

OPTIONAL:
    configure(**kw)                         # called with --param values BEFORE anything
                                            # else; use it to set N and any knobs
    repair(obj, rng) -> obj                 # fix constraint violations. An rng argument
      or repair(obj) -> obj                 # is strongly preferred: a DETERMINISTIC repair
                                            # drives every island to the same fixed point,
                                            # producing exactly the motif collapse this
                                            # harness warns about. Both signatures work.
    is_valid(obj) -> bool                   # hard feasibility gate. CAREFUL: if you define
                                            # both a penalising score() and is_valid(),
                                            # infeasible candidates are rejected before
                                            # they are ever scored, so the penalty never
                                            # does anything. Pick one strategy.
    seeds()      -> iterable of obj         # warm start: known-good objects (e.g. the
                                            # literature's best construction). Every island
                                            # starts from the best of these, so the run
                                            # measures improvement ON the record rather
                                            # than rediscovery of it.
    invariant(obj) -> hashable              # cheap structural fingerprint (degree sequence,
                                            # spectrum, canonical form). Used to keep the
                                            # archive structurally diverse and to make the
                                            # collapse warning meaningful. Define this.
    serialize(obj) -> str / deserialize(s) -> obj   # round-trippable persistence
    render(obj)  -> str                     # human-readable form for the global phase
    KNOWN_BEST   : float                    # published record, for calibration

Heuristic contract
------------------
Each .py file in --heuristics defines `build(N, rng) -> obj`: a PROGRAM that constructs a
candidate from a heuristic, not a fixed object. Heuristic modules are loaded by path with
no shared package context, so to reuse code between them, import by absolute path or put
the shared part in the spec and read it from there.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import inspect
import json
import os
import random
import sys
import time
from typing import Any, Callable


# ---------------------------------------------------------------- module loading

def load_module(path: str, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load_heuristics(directory: str) -> list[tuple[str, Callable]]:
    out = []
    if not os.path.isdir(directory):
        return out
    for fn in sorted(os.listdir(directory)):
        if not fn.endswith(".py") or fn.startswith("_"):
            continue
        path = os.path.join(directory, fn)
        try:
            mod = load_module(path, f"heur_{fn[:-3]}")
            if hasattr(mod, "build"):
                out.append((fn[:-3], mod.build))
            else:
                print(f"  ! {fn}: no build() — skipped", file=sys.stderr)
        except Exception as exc:  # a broken heuristic must not kill the run
            print(f"  ! {fn}: failed to load ({exc}) — skipped", file=sys.stderr)
    return out


# ---------------------------------------------------------------- spec adapters

class Spec:
    """Wraps the user's spec module, normalising the optional parts so the rest of the
    harness never has to ask whether a hook exists."""

    def __init__(self, mod, params: dict[str, str]):
        self.mod = mod
        if params:
            if hasattr(mod, "configure"):
                mod.configure(**{k: _coerce(v) for k, v in params.items()})
            else:
                # No configure(): set module attributes directly, so a plain spec can
                # still be parameterised without boilerplate.
                for k, v in params.items():
                    setattr(mod, k, _coerce(v))
        self.N = mod.N
        self.score = mod.score
        self.mutate = mod.mutate
        self.is_valid = getattr(mod, "is_valid", None)
        self.render = getattr(mod, "render", lambda o: repr(o))
        self.known_best = getattr(mod, "KNOWN_BEST", None)
        self._seeds = getattr(mod, "seeds", None)
        self._invariant = getattr(mod, "invariant", None)
        self._serialize = getattr(mod, "serialize", None)
        self._deserialize = getattr(mod, "deserialize", None)

        repair = getattr(mod, "repair", None)
        self.repair_takes_rng = False
        if repair is not None:
            try:
                self.repair_takes_rng = len(inspect.signature(repair).parameters) >= 2
            except (TypeError, ValueError):
                self.repair_takes_rng = False
        self._repair = repair

    def repair(self, obj, rng):
        if self._repair is None:
            return obj
        return self._repair(obj, rng) if self.repair_takes_rng else self._repair(obj)

    def seeds(self):
        return list(self._seeds()) if self._seeds else []

    def invariant(self, obj):
        """Structural fingerprint. Falls back to a hash of render(), which at least
        distinguishes objects that print differently — but define invariant() properly:
        the archive's diversity and the collapse warning both depend on it."""
        if self._invariant:
            return self._invariant(obj)
        return hashlib.blake2b(self.render(obj).encode("utf-8", "replace"),
                               digest_size=8).hexdigest()

    def serialize(self, obj) -> str:
        if self._serialize:
            return self._serialize(obj)
        return json.dumps(_jsonable(obj), sort_keys=True)


def _coerce(v: str):
    for cast in (int, float):
        try:
            return cast(v)
        except (TypeError, ValueError):
            pass
    if isinstance(v, str) and v.lower() in ("true", "false"):
        return v.lower() == "true"
    return v


def _jsonable(obj):
    if isinstance(obj, (set, frozenset)):
        return sorted(_jsonable(x) for x in obj)
    if isinstance(obj, (list, tuple)):
        return [_jsonable(x) for x in obj]
    if isinstance(obj, dict):
        return {str(k): _jsonable(v) for k, v in obj.items()}
    return obj


# ---------------------------------------------------------------- local search

def hill_climb(obj, spec: Spec, rng, steps: int, plateau_steps: int):
    """Mutate-and-keep, with repair after each mutation.

    Strictly-improving acceptance freezes instantly on problems whose objects are
    *maximal* under the constraint — every packing, covering and extremal-graph problem —
    because almost every legal move is score-neutral. So equal-scoring moves are accepted
    too, but only up to a budget: `plateau_steps` consecutive non-improving accepts before
    the walk gives up. That keeps the search moving across the plateau without letting it
    wander forever.
    """
    obj = spec.repair(obj, rng)
    cur = obj
    cur_score = spec.score(cur)
    best, best_score = cur, cur_score
    since_gain = 0

    for _ in range(steps):
        cand = spec.mutate(cur, rng)
        cand = spec.repair(cand, rng)
        if spec.is_valid and not spec.is_valid(cand):
            continue
        s = spec.score(cand)
        if s > cur_score:
            cur, cur_score = cand, s
            since_gain = 0
            if s > best_score:
                best, best_score = cand, s
        elif s == cur_score and since_gain < plateau_steps:
            cur = cand           # lateral move: same score, different structure
            since_gain += 1
        else:
            since_gain += 1
            if since_gain > plateau_steps:
                break
    return best, best_score


# ---------------------------------------------------------------- archive

class Archive:
    """Top-k structurally DISTINCT objects across the whole run.

    The global phase asks "what do the winners have in common?" — a question you cannot
    answer from `--islands` objects that all tie on score. This keeps a wide, deduplicated
    sample so there is something real to generalise from.
    """

    def __init__(self, spec: Spec, capacity: int):
        self.spec = spec
        self.capacity = capacity
        self.items: dict[Any, tuple[float, Any, str]] = {}  # invariant -> (score, obj, heuristic)

    def offer(self, obj, score: float, heuristic: str) -> None:
        try:
            key = self.spec.invariant(obj)
        except Exception:
            return
        prev = self.items.get(key)
        if prev is None or score > prev[0]:
            self.items[key] = (score, obj, heuristic)
        if len(self.items) > self.capacity:
            worst = min(self.items.items(), key=lambda kv: kv[1][0])[0]
            if worst != key or len(self.items) > self.capacity:
                self.items.pop(worst, None)

    def top(self, n: int | None = None):
        rows = sorted(self.items.items(), key=lambda kv: kv[1][0], reverse=True)
        return rows[:n] if n else rows


# ---------------------------------------------------------------- islands

class Island:
    """A sub-population evolving separately. Islands exist to stop the whole run
    collapsing onto one structural motif — a collapse that reads exactly like
    convergence and is the main way this method silently fails."""

    def __init__(self, idx: int, seed: int):
        self.idx = idx
        self.rng = random.Random(seed)
        self.best: Any = None
        self.best_score = float("-inf")
        self.best_heuristic = ""
        self.per_heuristic: dict[str, dict] = {}
        self.gains = 0

    def note(self, name: str, score: float, dt: float) -> None:
        st = self.per_heuristic.setdefault(name, {"best": float("-inf"), "calls": 0, "sec": 0.0})
        st["calls"] += 1
        st["sec"] += dt
        if score > st["best"]:
            st["best"] = score

    def offer(self, obj, score: float, heuristic: str) -> bool:
        if score > self.best_score:
            self.best, self.best_score, self.best_heuristic = obj, score, heuristic
            self.gains += 1
            return True
        return False


def run(spec: Spec, heuristics, islands: int, rounds: int, climb_steps: int,
        plateau_steps: int, exploit: float, archive_size: int,
        seed: int, patience: int, verbose: bool) -> dict:
    pops = [Island(i, seed + 1000 * i) for i in range(islands)]
    archive = Archive(spec, archive_size)
    t0 = time.time()

    # Warm start. AlphaEvolve's central mechanic is that each step locally improves the
    # PREVIOUS BEST — searching from scratch when the record is available on disk throws
    # away the strongest starting point there is.
    warm = spec.seeds()
    if warm:
        for isl in pops:
            for obj in warm:
                try:
                    o = spec.repair(obj, isl.rng)
                    s = spec.score(o)
                except Exception as exc:
                    print(f"  ! seed rejected: {exc}", file=sys.stderr)
                    continue
                isl.offer(o, s, "seed")
                archive.offer(o, s, "seed")
        if verbose:
            print(f"  warm start: {len(warm)} seed object(s), best score "
                  f"{max(i.best_score for i in pops):.6g}")

    stagnant = 0
    last_global = max((i.best_score for i in pops), default=float("-inf"))
    r = -1

    for r in range(rounds):
        for isl in pops:
            # Explore (fresh heuristic build) vs exploit (refine the incumbent).
            use_incumbent = isl.best is not None and isl.rng.random() < exploit
            t1 = time.time()
            if use_incumbent:
                name = "exploit:" + (isl.best_heuristic or "?")
                obj = spec.mutate(isl.best, isl.rng)
            else:
                name, build = heuristics[isl.rng.randrange(len(heuristics))]
                try:
                    obj = build(spec.N, isl.rng)
                except Exception as exc:
                    if verbose:
                        print(f"  ! heuristic {name} raised {exc}", file=sys.stderr)
                    continue
            try:
                obj, s = hill_climb(obj, spec, isl.rng, climb_steps, plateau_steps)
            except Exception as exc:
                if verbose:
                    print(f"  ! local search failed on {name}: {exc}", file=sys.stderr)
                continue
            isl.note(name, s, time.time() - t1)
            isl.offer(obj, s, name)
            archive.offer(obj, s, name)

        g = max(i.best_score for i in pops)
        if g > last_global:
            last_global = g
            stagnant = 0
        else:
            stagnant += 1

        if verbose and (r + 1) % max(1, rounds // 20) == 0:
            per = " ".join(f"{i.best_score:.4g}" for i in pops)
            print(f"  round {r+1}/{rounds}  global={g:.6g}  islands=[{per}]  archive={len(archive.items)}")

        if patience and stagnant >= patience:
            if verbose:
                print(f"  no global improvement for {patience} rounds — stopping at round {r+1}")
            break

    elapsed = time.time() - t0
    ranked = sorted(pops, key=lambda i: i.best_score, reverse=True)
    known = spec.known_best

    invariants = []
    for isl in pops:
        if isl.best is not None:
            try:
                invariants.append(spec.invariant(isl.best))
            except Exception:
                pass
    distinct_islands = len(set(invariants))

    result = {
        "elapsed_sec": round(elapsed, 2),
        "rounds_run": r + 1,
        "islands": islands,
        "warm_started": bool(warm),
        "global_best_score": ranked[0].best_score,
        "known_best": known,
        # None, not False, when there is no record: a blind run must not read as
        # "did not beat the record" when there is no record to beat.
        "beat_known": (ranked[0].best_score > known) if known is not None else None,
        "matched_known": (abs(ranked[0].best_score - known) < 1e-9) if known is not None else None,
        "island_scores": [i.best_score for i in ranked],
        "distinct_island_structures": distinct_islands,
        "archive_size": len(archive.items),
        "archive_distinct_structures": len(archive.items),
        "best_heuristics": [
            {"island": i.idx, "heuristic": i.best_heuristic, "score": i.best_score,
             "improvements": i.gains}
            for i in ranked
        ],
        "heuristic_stats": _merge_heuristic_stats(pops),
    }
    result["_archive"] = archive.top()
    return result


def _merge_heuristic_stats(pops) -> dict:
    out: dict[str, dict] = {}
    for isl in pops:
        for name, st in isl.per_heuristic.items():
            agg = out.setdefault(name, {"best": float("-inf"), "calls": 0, "sec": 0.0})
            agg["calls"] += st["calls"]
            agg["sec"] += st["sec"]
            agg["best"] = max(agg["best"], st["best"])
    for name, agg in out.items():
        agg["sec"] = round(agg["sec"], 2)
        agg["sec_per_call"] = round(agg["sec"] / agg["calls"], 4) if agg["calls"] else None
    return dict(sorted(out.items(), key=lambda kv: kv[1]["best"], reverse=True))


# ---------------------------------------------------------------- reporting

GLOBAL_PHASE_PROMPT = """
================= GLOBAL PHASE — THIS PART IS YOURS =================
The harness has finished the local phase. It cannot do the next step.

1. Read the ARCHIVE in {objdir} — {narchive} structurally distinct objects, best first.
   Not just the top one: the point is what they have in COMMON.
2. Name, in words, the shared structure. Be specific: "near-bipartite with one perturbed
   vertex", "supported on a modular residue class", "the polarity graph of a projective
   plane minus its absolute points". A vague description means you have not looked yet.
3. Write NEW heuristic files into {heurdir} that construct that pattern DELIBERATELY,
   with parameters, instead of hoping mutation stumbles into it again.
   Before you do: ask whether the local phase can already reach that structure on its
   own. If it can, building it in deliberately will change nothing — that is the most
   common way a correct global-phase insight produces zero gain.
4. Re-run. Keep the old heuristics; diversity is what keeps the islands from collapsing.
5. Stop when the score plateaus across ALL islands for two consecutive runs, or you beat
   KNOWN_BEST.

If you beat the known record: verify the object with a SECOND checker written from the
problem statement, not from the scorer. A scorer bug that flatters a candidate is the
most common false positive in this method.
=====================================================================
"""


def write_results(res: dict, spec: Spec, outdir: str, heurdir: str) -> None:
    os.makedirs(outdir, exist_ok=True)
    objdir = os.path.join(outdir, "archive")
    os.makedirs(objdir, exist_ok=True)

    archive = res.pop("_archive")
    manifest = []
    for rank, (key, (s, obj, heur)) in enumerate(archive):
        stem = f"{rank:02d}_score{s:.6g}_{heur.replace(':', '-')}"
        with open(os.path.join(objdir, stem + ".txt"), "w", encoding="utf-8") as fh:
            fh.write(f"score: {s}\nheuristic: {heur}\ninvariant: {key}\n\n{spec.render(obj)}\n")
        try:
            with open(os.path.join(objdir, stem + ".json"), "w", encoding="utf-8") as fh:
                fh.write(spec.serialize(obj))
        except Exception as exc:
            print(f"  ! could not serialize {stem}: {exc}", file=sys.stderr)
        manifest.append({"rank": rank, "score": s, "heuristic": heur,
                         "invariant": str(key), "file": stem})

    with open(os.path.join(outdir, "archive_manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=2)
    with open(os.path.join(outdir, "summary.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=2)

    print("\n" + json.dumps(res, ensure_ascii=False, indent=2))

    if res.get("beat_known"):
        print("\n*** BEAT THE KNOWN RECORD — verify independently before recording anything ***")
    elif res.get("matched_known"):
        print("\n(matched the known record — the scorer is calibrated; now push past it)")
    elif res.get("known_best") is not None:
        print(f"\n(below the known record {res['known_best']} — not yet a result)")
    else:
        print("\n(no KNOWN_BEST declared — this run is blind, so nothing here is calibrated)")

    # Structure-aware, not score-aware: islands tying on score while holding genuinely
    # different objects is fine and common. Identical STRUCTURE is the real warning.
    if res["islands"] > 1 and res.get("distinct_island_structures", 0) <= 1 \
            and not res.get("matched_known") and not res.get("beat_known"):
        print("(!) every island converged to the SAME STRUCTURE — motif collapse, not "
              "convergence. Add structurally different heuristics, or raise --exploit "
              "less, before trusting this plateau.")

    print(GLOBAL_PHASE_PROMPT.format(objdir=objdir, heurdir=heurdir,
                                     narchive=len(archive)))


# ---------------------------------------------------------------- cli

def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--spec", required=True, help="python file defining score/mutate/N")
    p.add_argument("--heuristics", required=True, help="directory of build() programs")
    p.add_argument("--out", default="./evolve_results")
    p.add_argument("--param", action="append", default=[], metavar="K=V",
                   help="passed to spec.configure(**kw), or set as a module attribute. "
                        "Repeatable: --param N=31 --param q=5")
    p.add_argument("--islands", type=int, default=4)
    p.add_argument("--rounds", type=int, default=200)
    p.add_argument("--climb-steps", type=int, default=500)
    p.add_argument("--plateau-steps", type=int, default=50,
                   help="consecutive non-improving accepts allowed before a climb gives up. "
                        "Raise it for problems whose objects are maximal under the constraint "
                        "(packings, extremal graphs), where nearly every legal move ties.")
    p.add_argument("--exploit", type=float, default=0.5,
                   help="probability of restarting a climb from the island's incumbent "
                        "instead of a fresh heuristic build. 0 = pure exploration.")
    p.add_argument("--archive", type=int, default=30,
                   help="how many structurally distinct objects to keep for the global phase")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--patience", type=int, default=0, help="stop after N rounds with no gain (0=off)")
    p.add_argument("--quiet", action="store_true")
    args = p.parse_args()

    params = {}
    for item in args.param:
        if "=" not in item:
            print(f"--param must be K=V, got {item!r}", file=sys.stderr)
            return 2
        k, v = item.split("=", 1)
        params[k] = v

    mod = load_module(os.path.abspath(args.spec), "spec")
    for required in ("score", "mutate", "N"):
        if not hasattr(mod, required):
            print(f"spec is missing `{required}`", file=sys.stderr)
            return 2
    spec = Spec(mod, params)

    heuristics = load_heuristics(os.path.abspath(args.heuristics))
    if not heuristics and not spec.seeds():
        print(f"no heuristics found in {args.heuristics} and no seeds() in the spec — "
              "write at least one build(N, rng)", file=sys.stderr)
        return 2

    print(f"spec: {args.spec}  N={spec.N}  heuristics={len(heuristics)}  "
          f"islands={args.islands}  exploit={args.exploit}")
    if spec.known_best is not None:
        print(f"known best: {spec.known_best}")
    if spec._repair is not None and not spec.repair_takes_rng:
        print("  (note) repair() takes no rng — a deterministic repair pushes every island "
              "to the same fixed point. Prefer repair(obj, rng).")

    res = run(spec, heuristics, args.islands, args.rounds, args.climb_steps,
              args.plateau_steps, args.exploit, args.archive,
              args.seed, args.patience, not args.quiet)
    write_results(res, spec, os.path.abspath(args.out), os.path.abspath(args.heuristics))
    return 0


if __name__ == "__main__":
    sys.exit(main())
