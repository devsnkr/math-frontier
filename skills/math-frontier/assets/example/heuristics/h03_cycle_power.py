"""Seed heuristic: circulant graph on a random connection set.

A structurally different family from the bipartite one — kept even when it scores worse,
because island diversity is what prevents the whole run collapsing onto one motif."""


def build(N, rng):
    k = rng.randint(1, max(1, N // 3))
    offsets = rng.sample(range(1, N // 2 + 1), min(k, N // 2))
    edges = set()
    for v in range(N):
        for d in offsets:
            u = (v + d) % N
            edges.add((min(u, v), max(u, v)))
    return frozenset(edges)
