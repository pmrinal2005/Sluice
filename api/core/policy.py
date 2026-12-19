def plan(
    tier_costs: list[float],
    q_hats: list[float],
    quality_gaps: list[float],
    mu: float,
    tiers: list[str],
) -> list[str]:
    if not 1 <= len(tiers) <= 4:
        raise ValueError
    keep = [len(tiers) - 1]
    for i in reversed(range(len(tiers) - 1)):
        den = tier_costs[keep[0]] - mu * sum(quality_gaps[i : keep[0]])
        if den > 0 and q_hats[i] * den > tier_costs[i]:
            keep.insert(0, i)
    return [tiers[i] for i in keep]
