"""Example spec for evolve.py — the PatternBoost running example.

Problem: among graphs on N vertices with no triangle, maximize the number of edges.
Mantel's theorem says the answer is floor(N^2/4), attained by the balanced complete
bipartite graph. Because the answer is known, this doubles as a CALIBRATION TEST: a
correct scorer plus a working local phase must reach KNOWN_BEST. If it does not, fix
the harness before pointing it at an open problem.

Copy this file as the template for a real spec. It exercises the full contract —
configure/invariant/repair-with-rng/serialize — so you can delete what you don't need
rather than guess at what exists.

Representation: frozenset of (i, j) with i < j.
"""

from __future__ import annotations

import itertools
import json

N = 20
KNOWN_BEST = (N * N) // 4  # Mantel


def configure(**kw):
    """Called with --param values before the run. Recomputing KNOWN_BEST here is the
    point: a stale record from the default N is worse than no record at all, because
    the harness would report `matched_known` against the wrong number."""
    global N, KNOWN_BEST
    if "N" in kw:
        N = int(kw["N"])
    KNOWN_BEST = (N * N) // 4


def _adj(edges):
    a = {v: set() for v in range(N)}
    for i, j in edges:
        a[i].add(j)
        a[j].add(i)
    return a


def is_valid(obj) -> bool:
    a = _adj(obj)
    return not any(a[i] & a[j] for i, j in obj)


def score(obj) -> float:
    """Edges, with a stiff penalty per triangle-participating edge.

    Penalising rather than rejecting keeps the search surface connected: repair can walk
    an infeasible candidate back to feasibility instead of it simply being discarded,
    which is what lets a generative seed with a few stray triangles still contribute.

    Note this spec defines BOTH score() and is_valid(). That combination is a trap in
    general — is_valid rejects candidates before the penalty can guide them — and it is
    safe here only because repair() always restores feasibility first. If you drop
    repair(), drop is_valid() too.
    """
    a = _adj(obj)
    bad = sum(1 for i, j in obj if a[i] & a[j])
    return len(obj) - 3.0 * bad


def repair(obj, rng):
    """Greedy repair, then greedy extension — deliberately dumb, per PatternBoost: the
    alternation with the global phase does the work, not local cleverness.

    The rng matters more than it looks. With a deterministic extension order every
    island converges to the same fixed point, because for extremal-graph problems the
    greedy order IS most of the answer — that is motif collapse arriving disguised as
    convergence.
    """
    edges = set(obj)
    while True:
        a = _adj(edges)
        offending = [(i, j) for i, j in edges if a[i] & a[j]]
        if not offending:
            break
        worst = max(offending, key=lambda e: (len(a[e[0]] & a[e[1]]), rng.random()))
        edges.discard(worst)

    a = _adj(edges)
    candidates = [p for p in itertools.combinations(range(N), 2) if p not in edges]
    rng.shuffle(candidates)
    for i, j in candidates:
        if not (a[i] & a[j]):
            edges.add((i, j))
            a[i].add(j)
            a[j].add(i)
    return frozenset(edges)


def mutate(obj, rng):
    """Returns a NEW frozenset — never modifies its argument. The incumbent is passed by
    reference, so an in-place mutation would silently corrupt the island's best."""
    edges = set(obj)
    for _ in range(rng.randint(1, 3)):
        i, j = sorted(rng.sample(range(N), 2))
        if (i, j) in edges:
            edges.discard((i, j))
        else:
            edges.add((i, j))
    return frozenset(edges)


def invariant(obj):
    """Cheap structural fingerprint: the degree sequence. Two graphs with different
    degree sequences are certainly different; identical ones are usually the same motif.
    Good enough to keep the archive diverse and to make the collapse warning mean
    something."""
    a = _adj(obj)
    return tuple(sorted((len(a[v]) for v in range(N)), reverse=True))


def serialize(obj) -> str:
    return json.dumps({"N": N, "edges": sorted(map(list, obj))})


def deserialize(s: str):
    return frozenset(tuple(e) for e in json.loads(s)["edges"])


def render(obj) -> str:
    a = _adj(obj)
    lines = [f"N: {N}   edges: {len(obj)}   triangle-free: {is_valid(obj)}"]
    lines.append("degree sequence: " + str(sorted((len(a[v]) for v in range(N)), reverse=True)))
    lines.append("adjacency:")
    for v in range(N):
        lines.append(f"  {v:2d}: {sorted(a[v])}")
    return "\n".join(lines)
