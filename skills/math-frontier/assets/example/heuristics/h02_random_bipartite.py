"""Seed heuristic: random 2-colouring, keep cross edges.

This is the kind of program a GLOBAL PHASE would write after noticing that every good
construction looks near-bipartite. It is included here to show what the output of an
abstraction step looks like as code — a parameterized family, not a fixed object."""


def build(N, rng):
    side = [rng.randrange(2) for _ in range(N)]
    return frozenset(
        (i, j)
        for i in range(N)
        for j in range(i + 1, N)
        if side[i] != side[j]
    )
