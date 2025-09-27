#!/usr/bin/env python3
"""Minimal reference scheduler:
- Loads a toy lineage graph + error map
- Finds hot granules (err*conf > THRESH)
- Computes minimal upstream cover (greedy)
- Packs under power/latency budgets (greedy knapsack)
"""
from typing import Dict, List, Set, Tuple

THRESH = 0.02  # example global threshold

class Granule:
    def __init__(self, gid: str, err: float, conf: float, joules: float, ms: float, deps: List[str] = None):
        self.gid = gid
        self.err = err
        self.conf = conf
        self.joules = joules
        self.ms = ms
        self.deps = deps or []

def hot(gr: Granule) -> bool:
    return gr.err * gr.conf > THRESH

def ancestors(graph: Dict[str, List[str]], node: str) -> Set[str]:
    # graph: parent -> [child]; we want reverse traversal
    rev = {}
    for p, childs in graph.items():
        for c in childs:
            rev.setdefault(c, []).append(p)
    seen, stack = set(), [node]
    while stack:
        n = stack.pop()
        for par in rev.get(n, []):
            if par not in seen:
                seen.add(par)
                stack.append(par)
    return seen

def minimal_upstream_cover(hotset: List[str], graph: Dict[str, List[str]]) -> List[str]:
    # Greedy set cover: prefer parents that cover most uncovered hot descendants
    # Precompute descendants per parent
    rev = {}
    for p, childs in graph.items():
        for c in childs:
            rev.setdefault(c, []).append(p)
    # naive: use all ancestors of each hot node as candidates
    candidates = set()
    for h in hotset:
        candidates |= ancestors(graph, h)
    covered: Set[str] = set()
    cover_list: List[str] = []
    hotset_set = set(hotset)
    # Map parent -> which hot nodes it reaches
    reach = {cand: set() for cand in candidates}
    # Build forward reachability
    # For each candidate, do a DFS forward to see which hot nodes it covers
    # Build forward graph: node -> children
    fwd = graph
    for cand in candidates:
        seen = set([cand])
        stack = [cand]
        while stack:
            n = stack.pop()
            for ch in fwd.get(n, []):
                if ch not in seen:
                    seen.add(ch)
                    stack.append(ch)
                    if ch in hotset_set:
                        reach[cand].add(ch)
    # Greedy selection
    while covered != hotset_set and reach:
        best = max(reach.items(), key=lambda kv: len(kv[1] - covered))[0]
        gain = reach[best] - covered
        if not gain:
            break
        cover_list.append(best)
        covered |= reach[best]
        # remove best to avoid reselect
        reach.pop(best, None)
    return cover_list

def budgeted_pack(cands: List[str], granules: Dict[str, Granule], power_cap: float, latency_cap: float) -> List[str]:
    # Greedy by benefit per (J + 0.1*ms)
    scored = []
    for gid in cands:
        g = granules.get(gid)
        if not g:
            continue
        gain = g.err * g.conf
        denom = g.joules + 0.1 * g.ms
        score = gain / max(denom, 1e-6)
        scored.append((score, gid))
    scored.sort(reverse=True)
    sel, p_used, t_used = [], 0.0, 0.0
    for _, gid in scored:
        g = granules[gid]
        if p_used + g.joules <= power_cap and t_used + g.ms <= latency_cap:
            sel.append(gid)
            p_used += g.joules
            t_used += g.ms
    return sel

def demo():
    # Toy lineage graph (parent -> [children])
    graph = {
        "part_A1": ["tile_1", "tile_2"],
        "part_A2": ["tile_3"],
        "tile_1": ["out_1"],
        "tile_2": ["out_2"],
        "tile_3": ["out_3"],
    }
    # Granules with synthetic error/costs
    granules = {
        "out_1": Granule("out_1", err=0.03, conf=0.8, joules=5, ms=10),
        "out_2": Granule("out_2", err=0.001, conf=0.9, joules=5, ms=10),
        "out_3": Granule("out_3", err=0.05, conf=0.6, joules=5, ms=10),
        "tile_1": Granule("tile_1", err=0.02, conf=0.9, joules=12, ms=20),
        "tile_2": Granule("tile_2", err=0.0, conf=1.0, joules=10, ms=15),
        "tile_3": Granule("tile_3", err=0.015, conf=0.9, joules=10, ms=15),
        "part_A1": Granule("part_A1", err=0.01, conf=1.0, joules=30, ms=50),
        "part_A2": Granule("part_A2", err=0.005, conf=1.0, joules=28, ms=45),
    }
    hotset = [gid for gid, g in granules.items() if hot(g)]
    print("Hot granules:", hotset)
    cover = minimal_upstream_cover(hotset, graph)
    print("Minimal upstream cover:", cover)
    cstar = budgeted_pack(cover, granules, power_cap=40, latency_cap=70)
    print("Budgeted selection (C*):", cstar)

if __name__ == "__main__":
    demo()
