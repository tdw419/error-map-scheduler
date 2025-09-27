import networkx as nx
from dataclasses import dataclass, field
from typing import List, Dict, Set

# --- Data Structures ---

@dataclass
class Granule:
    id: str
    granularity: str  # e.g., 'partition', 'segment', 'tile'
    cost_joules: float
    cost_ms: float

@dataclass
class Error:
    granule_id: str
    error_value: float
    confidence: float

# --- Cost and Gain Model ---

def get_granule_gain(granule: Granule, hot_spots_covered: List[Error]) -> float:
    """Calculates the total error covered by a granule."""
    total_error = sum(e.error_value * e.confidence for e in hot_spots_covered)
    return total_error

def get_granularity_weight(granularity: str) -> float:
    """Prioritizes coarser-grained fixes."""
    weights = {
        'partition': 1.5,
        'segment': 1.0,
        'tile': 0.8,
    }
    return weights.get(granularity, 1.0)

# --- Core Scheduling Algorithms ---

def minimal_upstream_cover(
    hot_spots: List[Error],
    lineage_graph: nx.DiGraph,
    granule_map: Dict[str, Granule],
    delta_cache_hits: Set[str] = None
) -> Set[str]:
    """
    Calculates the minimal, most efficient set of upstream tasks to fix downstream errors.
    """
    if delta_cache_hits is None:
        delta_cache_hits = set()

    # 1. Back-Project to find all possible upstream fixes
    possible_fixes = set()
    for spot in hot_spots:
        if spot.granule_id in lineage_graph:
            ancestors = nx.ancestors(lineage_graph, spot.granule_id)
            possible_fixes.update(ancestors)

    # Filter out fixes that have a delta cache hit
    valid_fixes = {fix_id for fix_id in possible_fixes if fix_id not in delta_cache_hits}

    # 2. Granularity-Aware Greedy Set Cover
    minimal_cover_set = set()
    uncovered_spots = {spot.granule_id: spot for spot in hot_spots}

    while uncovered_spots:
        best_fix = None
        best_fix_score = -1

        for fix_id in valid_fixes:
            fix_granule = granule_map[fix_id]

            # Find which uncovered spots this fix would cover
            descendants = nx.descendants(lineage_graph, fix_id)
            covered_spot_ids = {spot_id for spot_id in uncovered_spots if spot_id in descendants or spot_id == fix_id}

            if not covered_spot_ids:
                continue

            spots_this_fix_covers = [uncovered_spots[sid] for sid in covered_spot_ids]

            gain = get_granule_gain(fix_granule, spots_this_fix_covers)
            granularity_score = get_granularity_weight(fix_granule.granularity)

            # Score prioritizes high-gain, coarse-grained fixes
            score = gain * granularity_score

            if score > best_fix_score:
                best_fix_score = score
                best_fix = fix_id

        if best_fix is None:
            # No more valid fixes can cover the remaining spots
            break

        minimal_cover_set.add(best_fix)
        valid_fixes.remove(best_fix)

        # Update uncovered spots
        descendants_of_best_fix = nx.descendants(lineage_graph, best_fix)
        spots_to_remove = {spot_id for spot_id in uncovered_spots if spot_id in descendants_of_best_fix or spot_id == best_fix}
        for spot_id in spots_to_remove:
            del uncovered_spots[spot_id]

    return minimal_cover_set


def budgeted_pack(
    candidate_set: Set[str],
    granule_map: Dict[str, Granule],
    hot_spots: List[Error],
    lineage_graph: nx.DiGraph,
    power_budget_joules: float,
    latency_budget_ms: float,
    lambda_latency: float = 0.1  # Weight to balance joules vs. ms
) -> Set[str]:
    """
    Selects the final set of tasks to run based on a greedy knapsack approximation.
    """

    candidate_priorities = []
    for gid in candidate_set:
        granule = granule_map[gid]

        # Calculate gain for this specific granule
        descendants = nx.descendants(lineage_graph, gid)
        spots_covered = [spot for spot in hot_spots if spot.granule_id in descendants or spot.granule_id == gid]
        gain = get_granule_gain(granule, spots_covered)

        # Calculate a composite cost
        cost = granule.cost_joules + (lambda_latency * granule.cost_ms)

        if cost > 0:
            priority_score = gain / cost
            candidate_priorities.append((priority_score, gid))

    # Sort by priority score, descending
    sorted_candidates = sorted(candidate_priorities, key=lambda x: x[0], reverse=True)

    final_tasks = set()
    power_used = 0.0
    latency_used = 0.0

    for _, gid in sorted_candidates:
        granule = granule_map[gid]
        if (power_used + granule.cost_joules <= power_budget_joules and
            latency_used + granule.cost_ms <= latency_budget_ms):

            final_tasks.add(gid)
            power_used += granule.cost_joules
            latency_used += granule.cost_ms

    print(f"\n--- Budgeted Packing Results ---")
    print(f"Power Used: {power_used:.2f} / {power_budget_joules:.2f} Joules")
    print(f"Latency Used: {latency_used:.2f} / {latency_budget_ms:.2f} ms")

    return final_tasks


# --- Simulation ---

def run_simulation():
    # 1. Define Granules (the nodes in our graph)
    granules = {
        'etl_part_A': Granule('etl_part_A', 'partition', 100, 500),
        'etl_part_B': Granule('etl_part_B', 'partition', 120, 600),
        'search_seg_1': Granule('search_seg_1', 'segment', 20, 100),
        'search_seg_2': Granule('search_seg_2', 'segment', 25, 120),
        'search_seg_3': Granule('search_seg_3', 'segment', 18, 90),
        'ml_tile_1a': Granule('ml_tile_1a', 'tile', 5, 30),
        'ml_tile_1b': Granule('ml_tile_1b', 'tile', 5, 30),
        'ml_tile_2a': Granule('ml_tile_2a', 'tile', 6, 35),
        'ml_tile_3a': Granule('ml_tile_3a', 'tile', 4, 25),
        'ml_tile_3b': Granule('ml_tile_3b', 'tile', 4, 25),
    }

    # 2. Define Lineage Graph (dependencies)
    lineage = nx.DiGraph()
    lineage.add_edges_from([
        ('etl_part_A', 'search_seg_1'),
        ('etl_part_A', 'search_seg_2'),
        ('etl_part_B', 'search_seg_3'),
        ('search_seg_1', 'ml_tile_1a'),
        ('search_seg_1', 'ml_tile_1b'),
        ('search_seg_2', 'ml_tile_2a'),
        ('search_seg_3', 'ml_tile_3a'),
        ('search_seg_3', 'ml_tile_3b'),
    ])

    # 3. Define Hot Spots (downstream errors)
    hot_spots = [
        Error('ml_tile_1a', 0.8, 0.95),
        Error('ml_tile_1b', 0.7, 0.99),
        Error('ml_tile_3b', 0.9, 0.90),
    ]

    print("--- Simulation Start ---")
    print(f"Detected Hot Spots: {[e.granule_id for e in hot_spots]}")

    # 4. Run the minimal_upstream_cover algorithm
    # Simulate a cache hit on a potential fix to test pruning
    delta_cache_hits = {'search_seg_2'}

    minimal_cover = minimal_upstream_cover(hot_spots, lineage, granules, delta_cache_hits)
    print(f"\nMinimal Upstream Cover (C): {minimal_cover}")
    print("Note: 'etl_part_A' is chosen over 'search_seg_1' because it's a coarser-grained fix covering the same downstream errors.")

    # 5. Run the budgeted_pack algorithm
    power_budget = 110.0
    latency_budget = 550.0

    final_recompute_set = budgeted_pack(minimal_cover, granules, hot_spots, lineage, power_budget, latency_budget)
    print(f"\nFinal Recompute Set (C*): {final_recompute_set}")
    print("Note: 'etl_part_B' might be excluded if it exceeds the budget, even if it's in the minimal cover.")
    print("\n--- Simulation End ---")

if __name__ == "__main__":
    run_simulation()