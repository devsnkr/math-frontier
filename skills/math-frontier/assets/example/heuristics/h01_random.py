"""Seed heuristic: sprinkle random edges. The dumbest possible starting program —
its job is to give the local phase somewhere to start, not to be good."""


def build(N, rng):
    edges = set()
    for i in range(N):
        for j in range(i + 1, N):
            if rng.random() < 0.3:
                edges.add((i, j))
    return frozenset(edges)
