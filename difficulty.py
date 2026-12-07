"""
difficulty.py — Difficulty scaling and configuration for endless mode.
"""

# Difficulty scaling parameters
DIFFICULTY_CONFIG = {
    # Distance thresholds for difficulty tiers
    "tiers": [
        {"distance": 0, "name": "Novice", "enemy_mult": 1.0, "pickup_mult": 1.0, "gap_mult": 0.8},
        {"distance": 500, "name": "Apprentice", "enemy_mult": 1.2, "pickup_mult": 0.9, "gap_mult": 0.9},
        {"distance": 1500, "name": "Adept", "enemy_mult": 1.5, "pickup_mult": 0.75, "gap_mult": 1.0},
        {"distance": 3000, "name": "Expert", "enemy_mult": 1.8, "pickup_mult": 0.6, "gap_mult": 1.1},
        {"distance": 5000, "name": "Master", "enemy_mult": 2.0, "pickup_mult": 0.5, "gap_mult": 1.2},
        {"distance": 8000, "name": "Grandmaster", "enemy_mult": 2.5, "pickup_mult": 0.4, "gap_mult": 1.3},
        {"distance": 12000, "name": "Legendary", "enemy_mult": 3.0, "pickup_mult": 0.3, "gap_mult": 1.4},
    ],
    # Hard caps to keep game playable
    "max_enemy_multiplier": 3.0,
    "min_pickup_multiplier": 0.3,
    "max_gap_width": 180,
    "max_platform_height": 180,
    # Score multipliers
    "distance_score_mult": 1,
    "gem_score": 25,
    "kill_score_base": 50,
    "combo_kill_bonus": 10,
}


def get_difficulty_tier(distance):
    """Get the difficulty tier for a given distance."""
    for tier in reversed(DIFFICULTY_CONFIG["tiers"]):
        if distance >= tier["distance"]:
            return tier
    return DIFFICULTY_CONFIG["tiers"][0]


def get_difficulty_multipliers(distance):
    """Get enemy, pickup, and gap multipliers for distance."""
    tier = get_difficulty_tier(distance)
    return {
        "enemy": min(tier["enemy_mult"], DIFFICULTY_CONFIG["max_enemy_multiplier"]),
        "pickup": max(tier["pickup_mult"], DIFFICULTY_CONFIG["min_pickup_multiplier"]),
        "gap": tier["gap_mult"],
    }


def calculate_score(distance, gems, kills, combo=0):
    """Calculate total score."""
    cfg = DIFFICULTY_CONFIG
    score = int(distance) * cfg["distance_score_mult"]
    score += gems * cfg["gem_score"]
    score += kills * cfg["kill_score_base"]
    score += combo * cfg["combo_kill_bonus"]
    return score


def get_max_gap_width(distance):
    """Get maximum allowed gap width at distance (capped for playability)."""
    tier = get_difficulty_tier(distance)
    base = 120
    scaled = int(base * tier["gap_mult"])
    return min(scaled, DIFFICULTY_CONFIG["max_gap_width"])


def get_max_platform_height(distance):
    """Get maximum platform height at distance (capped for playability)."""
    return DIFFICULTY_CONFIG["max_platform_height"]


def get_tier_name(distance):
    """Get human-readable tier name."""
    return get_difficulty_tier(distance)["name"]