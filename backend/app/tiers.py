TIERS = [
    {"tier": 1, "name": "Newcomer",   "min_stamps": 0},
    {"tier": 2, "name": "Traveler",   "min_stamps": 1},
    {"tier": 3, "name": "Explorer",   "min_stamps": 5},
    {"tier": 4, "name": "Adventurer", "min_stamps": 10},
    {"tier": 5, "name": "Pathfinder", "min_stamps": 20},
    {"tier": 6, "name": "Architect",  "min_stamps": 35},
]


def get_tier(active_stamp_count: int) -> dict:
    current = TIERS[0]
    for t in TIERS:
        if active_stamp_count >= t["min_stamps"]:
            current = t
    next_tier = next((t for t in TIERS if t["tier"] == current["tier"] + 1), None)
    return {
        "tier": current["tier"],
        "name": current["name"],
        "min_stamps": current["min_stamps"],
        "next_tier": next_tier,
    }
