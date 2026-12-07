"""
entities.py — Game-state factories and shared entity helpers.
"""

import random
import time
import pygame

from config import (
    GROUND, GUARD_HP, BAT_HP, MAGE_HP, ARCHER_HP, BRUTE_HP,
    SHADOW_GUARD_HP, WRAITH_HP, SHADOW_MAGE_HP, SHADOW_BRUTE_HP,
    SKELETON_HP, BONE_ARCHER_HP, BONE_MAGE_HP, BONE_BRUTE_HP,
    VOID_WALKER_HP, VOID_MAGE_HP, VOID_BRUTE_HP,
    INVULN_FRAMES, COMBO_TIMEOUT,
    WRAITH_DIVE_CD, VOID_WALKER_TELEPORT_CD,
    ENDLESS_KILL_GOAL, ENDLESS_BOSS_INTERVAL, ENDLESS_THEME_FADE,
)
from levels import LEVELS
from anim import new_anim, spawn_effect
from level_gen import LevelGenerator, theme_label


def clamp(v, a, b):
    return max(a, min(b, v))


def iter_solid_platforms(g):
    """Yield every currently solid platform rect (static, intact collapsing, moving)."""
    for pl in g["platforms"]:
        yield pl
    for cp in g.get("collapsing_platforms", ()):
        if cp["state"] != "fallen":
            yield cp["rect"]
    for mp in g.get("moving_platforms", ()):
        yield mp["rect"]


def on_floor(g):
    p = g["p"]
    segments = g.get("ground_segments", [(0, g.get("world", 10**9))])
    if p.bottom >= GROUND and any(p.right > left and p.left < right for left, right in segments):
        return True
    for pl in iter_solid_platforms(g):
        if pl.top == p.bottom and p.right > pl.left and p.left < pl.right:
            return True
    return False


def aabb(a, b):
    return a.colliderect(b)


def make_enemy(spec):
    t = spec["type"]
    if t == "guard":
        return {
            "type": "guard",
            "r": pygame.Rect(spec["x"], spec["y"], 34, 48),
            "hp": GUARD_HP, "max_hp": GUARD_HP, "d": 1,
            "lo": spec["lo"], "hi": spec["hi"],
            "state": "patrol", "state_t": 0, "attack_cd": 0, "telegraph": 0,
            "stagger": 0, "flash": 0, "phase": random.random() * 6, "anim": 0,
            "anim_state": new_anim("walk"),
        }
    if t == "bat":
        return {
            "type": "bat",
            "r": pygame.Rect(spec["x"], spec["y"], 30, 26),
            "hp": BAT_HP, "max_hp": BAT_HP, "d": 1,
            "lo": spec["lo"], "hi": spec["hi"], "base_y": spec["y"],
            "state": "patrol", "state_t": 0,
            "stagger": 0, "flash": 0, "phase": random.random() * 6,
            "anim": 0, "dive_cd": 120, "anim_state": new_anim("hover"),
        }
    if t == "mage":
        return {
            "type": "mage",
            "r": pygame.Rect(spec["x"], spec["y"], 34, 48),
            "hp": MAGE_HP, "max_hp": MAGE_HP, "d": 1,
            "lo": spec["lo"], "hi": spec["hi"],
            "state": "patrol", "state_t": 0, "charge_t": 0, "fire_cd": 90,
            "stagger": 0, "flash": 0, "phase": random.random() * 6, "anim": 0,
            "anim_state": new_anim("idle"),
        }
    if t == "archer":
        return {
            "type": "archer",
            "r": pygame.Rect(spec["x"], spec["y"], 32, 48),
            "hp": ARCHER_HP, "max_hp": ARCHER_HP, "d": spec.get("d", -1),
            "lo": spec["lo"], "hi": spec["hi"],
            "state": "patrol", "state_t": 0, "fire_cd": 80,
            "stagger": 0, "flash": 0, "phase": random.random() * 6, "anim": 0,
            "anim_state": new_anim("walk"),
        }
    if t == "brute":
        return {
            "type": "brute",
            "r": pygame.Rect(spec["x"], spec["y"], 44, 56),
            "hp": BRUTE_HP, "max_hp": BRUTE_HP, "d": spec.get("d", -1),
            "lo": spec["lo"], "hi": spec["hi"],
            "state": "patrol", "state_t": 0, "attack_cd": 0, "telegraph": 0,
            "stagger": 0, "flash": 0, "phase": random.random() * 6, "anim": 0,
            "anim_state": new_anim("walk"),
        }

    # --- Shadow Realm enemies ---
    if t == "shadow_guard":
        return {
            "type": "shadow_guard",
            "r": pygame.Rect(spec["x"], spec["y"], 34, 48),
            "hp": SHADOW_GUARD_HP, "max_hp": SHADOW_GUARD_HP, "d": 1,
            "lo": spec["lo"], "hi": spec["hi"],
            "state": "patrol", "state_t": 0, "attack_cd": 0, "telegraph": 0,
            "stagger": 0, "flash": 0, "phase": random.random() * 6, "anim": 0,
            "phased": False, "phase_timer": 0,
            "anim_state": new_anim("walk"),
        }
    if t == "wraith":
        return {
            "type": "wraith",
            "r": pygame.Rect(spec["x"], spec["y"], 30, 40),
            "hp": WRAITH_HP, "max_hp": WRAITH_HP, "d": 1,
            "lo": spec["lo"], "hi": spec["hi"], "base_y": spec["y"],
            "state": "patrol", "state_t": 0,
            "stagger": 0, "flash": 0, "phase": random.random() * 6,
            "anim": 0, "dive_cd": WRAITH_DIVE_CD, "anim_state": new_anim("hover"),
            "phased": False,
        }
    if t == "shadow_mage":
        return {
            "type": "shadow_mage",
            "r": pygame.Rect(spec["x"], spec["y"], 34, 48),
            "hp": SHADOW_MAGE_HP, "max_hp": SHADOW_MAGE_HP, "d": 1,
            "lo": spec["lo"], "hi": spec["hi"],
            "state": "patrol", "state_t": 0, "charge_t": 0, "fire_cd": 80,
            "stagger": 0, "flash": 0, "phase": random.random() * 6, "anim": 0,
            "phased": False,
            "anim_state": new_anim("idle"),
        }
    if t == "shadow_brute":
        return {
            "type": "shadow_brute",
            "r": pygame.Rect(spec["x"], spec["y"], 48, 60),
            "hp": SHADOW_BRUTE_HP, "max_hp": SHADOW_BRUTE_HP, "d": spec.get("d", -1),
            "lo": spec["lo"], "hi": spec["hi"],
            "state": "patrol", "state_t": 0, "attack_cd": 0, "telegraph": 0,
            "stagger": 0, "flash": 0, "phase": random.random() * 6, "anim": 0,
            "phased": False,
            "anim_state": new_anim("walk"),
        }

    # --- Bone Wastes enemies ---
    if t == "skeleton":
        return {
            "type": "skeleton",
            "r": pygame.Rect(spec["x"], spec["y"], 32, 48),
            "hp": SKELETON_HP, "max_hp": SKELETON_HP, "d": 1,
            "lo": spec["lo"], "hi": spec["hi"],
            "state": "patrol", "state_t": 0, "attack_cd": 0, "telegraph": 0,
            "stagger": 0, "flash": 0, "phase": random.random() * 6, "anim": 0,
            "reforming": False, "reform_timer": 0,
            "anim_state": new_anim("walk"),
        }
    if t == "bone_archer":
        return {
            "type": "bone_archer",
            "r": pygame.Rect(spec["x"], spec["y"], 32, 48),
            "hp": BONE_ARCHER_HP, "max_hp": BONE_ARCHER_HP, "d": spec.get("d", -1),
            "lo": spec["lo"], "hi": spec["hi"],
            "state": "patrol", "state_t": 0, "fire_cd": 70,
            "stagger": 0, "flash": 0, "phase": random.random() * 6, "anim": 0,
            "reforming": False, "reform_timer": 0,
            "anim_state": new_anim("walk"),
        }
    if t == "bone_mage":
        return {
            "type": "bone_mage",
            "r": pygame.Rect(spec["x"], spec["y"], 34, 48),
            "hp": BONE_MAGE_HP, "max_hp": BONE_MAGE_HP, "d": 1,
            "lo": spec["lo"], "hi": spec["hi"],
            "state": "patrol", "state_t": 0, "charge_t": 0, "fire_cd": 75,
            "stagger": 0, "flash": 0, "phase": random.random() * 6, "anim": 0,
            "reforming": False,
            "anim_state": new_anim("idle"),
        }
    if t == "bone_brute":
        return {
            "type": "bone_brute",
            "r": pygame.Rect(spec["x"], spec["y"], 46, 58),
            "hp": BONE_BRUTE_HP, "max_hp": BONE_BRUTE_HP, "d": spec.get("d", -1),
            "lo": spec["lo"], "hi": spec["hi"],
            "state": "patrol", "state_t": 0, "attack_cd": 0, "telegraph": 0,
            "stagger": 0, "flash": 0, "phase": random.random() * 6, "anim": 0,
            "reforming": False,
            "anim_state": new_anim("walk"),
        }

    # --- Void Between enemies ---
    if t == "void_walker":
        return {
            "type": "void_walker",
            "r": pygame.Rect(spec["x"], spec["y"], 34, 48),
            "hp": VOID_WALKER_HP, "max_hp": VOID_WALKER_HP, "d": 1,
            "lo": spec["lo"], "hi": spec["hi"],
            "state": "patrol", "state_t": 0, "attack_cd": 0, "telegraph": 0,
            "stagger": 0, "flash": 0, "phase": random.random() * 6, "anim": 0,
            "teleport_cd": VOID_WALKER_TELEPORT_CD, "blink_timer": 0,
            "anim_state": new_anim("walk"),
        }
    if t == "void_mage":
        return {
            "type": "void_mage",
            "r": pygame.Rect(spec["x"], spec["y"], 36, 50),
            "hp": VOID_MAGE_HP, "max_hp": VOID_MAGE_HP, "d": 1,
            "lo": spec["lo"], "hi": spec["hi"],
            "state": "patrol", "state_t": 0, "charge_t": 0, "fire_cd": 65,
            "stagger": 0, "flash": 0, "phase": random.random() * 6, "anim": 0,
            "reality_shift_timer": 0,
            "anim_state": new_anim("idle"),
        }
    if t == "void_brute":
        return {
            "type": "void_brute",
            "r": pygame.Rect(spec["x"], spec["y"], 50, 64),
            "hp": VOID_BRUTE_HP, "max_hp": VOID_BRUTE_HP, "d": spec.get("d", -1),
            "lo": spec["lo"], "hi": spec["hi"],
            "state": "patrol", "state_t": 0, "attack_cd": 0, "telegraph": 0,
            "stagger": 0, "flash": 0, "phase": random.random() * 6, "anim": 0,
            "void_charge": 0,
            "anim_state": new_anim("walk"),
        }


def new_game(level_idx, state="play", replay=None):
    lv = LEVELS[level_idx]
    if replay is not None:
        random.seed(getattr(replay, "seed", 0))
    platforms = [pygame.Rect(p) for p in lv["platforms"]]
    ground_segments = list(lv.get("ground_segments", [(0, lv["world"])]))
    gems      = [pygame.Rect(x - 10, y - 10, 20, 20) for x, y in lv["gems"]]
    apples    = [pygame.Rect(x - 10, y - 10, 20, 20) for x, y in lv["apples"]]
    hearts    = [pygame.Rect(x - 10, y - 10, 20, 20) for x, y in lv["hearts"]]
    enemies   = [make_enemy(spec) for spec in lv["enemies"]]

    hazards = lv.get("hazards", [])
    spikes = [
        pygame.Rect(h["x"], h["y"], h["w"], h.get("h", 18))
        for h in hazards if h.get("type") == "spikes"
    ]
    collapsing_platforms = [
        {
            "rect": pygame.Rect(h["x"], h["y"], h["w"], h.get("h", 16)),
            "orig_y": h["y"],
            "state": "solid",
            "timer": 0,
        }
        for h in hazards if h.get("type") == "collapse"
    ]
    moving_platforms = [
        {
            "rect": pygame.Rect(m["x"], m["y"], m["w"], m.get("h", 16)),
            "start_x": m["x"], "start_y": m["y"],
            "dx": m.get("dx", 0), "dy": m.get("dy", 0),
            "speed": m.get("speed", 1.8),
            "t": m.get("phase", 0.0),
            "vx": 0, "vy": 0,
            "style": m.get("style", "cart"),
        }
        for m in lv.get("moving", [])
    ]
    vision_zones = [dict(vz) for vz in lv.get("vision_zones", [])]

    boss = None
    if "boss" in lv:
        b = lv["boss"]
        phases = b.get("phases", 1)
        boss = {
            "r": pygame.Rect(b["x"], b["y"], 90, 110),
            "hp": b["hp"], "max_hp": b["hp"],
            "phases": phases,
            "name": b.get("name", "Captain of the Guard" if phases == 1 else "Grand Vizier"),
            "home_x": b["x"],
            "facing": -1,
            "state": "idle", "timer": 60, "flash": 0, "phase": 1,
            "teleport_target": None, "teleport_t": 0,
            "anim": new_anim("idle"),
        }

    start_x, start_y = lv["start"]
    return {
        "p": pygame.Rect(start_x, start_y, 28, 52),
        "vy": 0.0, "face": 1, "anim": 0, "on_ground": False,
        "lives": 3, "score": 0, "apples": 5,
        "combo": 0, "combo_timer": 0, "best_combo": 0, "inv": 0,
        "state": "idle", "state_t": 0,
        "attack_hits": set(), "attack_chain": 0, "attack_chain_t": 0,
        "charge": 0, "charging": False, "attack_charge": 0, "attack_damage": 1,
        "parry_active": 0, "parry_cd": 0, "parry_resolved": False,
        "roll_t": 0, "roll_cd": 0, "stealth": 0, "sword": 0,
        "stealth_unlocked": level_idx >= 2,
        "stealth_level": bool(lv.get("stealth_level", False)),
        "alarm": False, "alarm_timer": 0, "alarm_spawned": False,
        "stealth_bonus": False, "lava_floor_active": False,
        "sandstorm": lv.get("sandstorm"),
        "shots": [], "fireballs": [],
        "platforms": platforms, "ground_segments": ground_segments, "gems": gems,
        "apples_map": apples, "hearts": hearts,
        "spikes": spikes, "collapsing_platforms": collapsing_platforms,
        "moving_platforms": moving_platforms, "vision_zones": vision_zones,
        "enemies": enemies, "boss": boss,
        "scarf": [], "tick": 0, "shake": 0,
        "state_name": state, "level": level_idx, "world": lv["world"],
        "exit_x": lv["exit_x"], "checkpoints": list(lv["checkpoints"]),
        "last_checkpoint": 0, "ember_timer": 60, "embers": [],
        "damage_taken": 0, "gems_collected": 0, "kills": 0,
        "gems_total": len(gems),
        "theme": lv.get("theme", "dungeon"),
        "hero_anim": new_anim("idle"),
        "effects": [], "lava_bubbles": [],
        "victory_t": 0, "defeat_t": 0,
        "start_time": time.time(),
        "elapsed": 0.0,
        "boss_flawless": True,
        "debug": False,
        "replay": replay,
        "replay_mode": replay is not None and len(replay.events) > 0,
        "replay_event_idx": 0,
        "replay_snap_idx": 0,
        "prev_buttons": {},
    }


def new_endless_game(seed=0, state="play", replay=None):
    """Create a new endless Level 1 game with procedural generation."""
    if replay is not None:
        random.seed(getattr(replay, "seed", 0))

    # Initialize level generator
    level_gen = LevelGenerator(seed)

    # Get all generated content from active chunks.  Mark those chunks as
    # spawned so the per-frame streamer never duplicates their contents.
    platforms = level_gen.get_all_platforms()
    ground_segments = level_gen.get_all_ground_segments()
    gems = level_gen.get_all_gems()
    apples = level_gen.get_all_apples()
    hearts = level_gen.get_all_hearts()
    enemies = level_gen.get_all_enemies()
    spikes = level_gen.get_all_spikes()
    for chunk in level_gen.chunks:
        chunk["spawned"] = True

    # Endless mode has no boss, no exit, no checkpoints in traditional sense
    # World is effectively infinite, but we track a practical limit
    world_width = 50000  # Soft cap

    # Start position
    start_x, start_y = 80, GROUND - 52

    g = {
        "p": pygame.Rect(start_x, start_y, 28, 52),
        "vy": 0.0, "face": 1, "anim": 0, "on_ground": False,
        "lives": 3, "score": 0, "apples": 5,
        "combo": 0, "combo_timer": 0, "best_combo": 0, "inv": 0,
        "state": "idle", "state_t": 0,
        "attack_hits": set(), "attack_chain": 0, "attack_chain_t": 0,
        "charge": 0, "charging": False, "attack_charge": 0, "attack_damage": 1,
        "parry_active": 0, "parry_cd": 0, "parry_resolved": False,
        "roll_t": 0, "roll_cd": 0, "stealth": 0, "sword": 0,
        "stealth_unlocked": True,  # Available from start in endless
        "stealth_level": False,
        "alarm": False, "alarm_timer": 0, "alarm_spawned": False,
        "stealth_bonus": False, "lava_floor_active": False,
        "sandstorm": None,
        "shots": [], "fireballs": [],
        "platforms": platforms, "ground_segments": ground_segments, "gems": gems,
        "apples_map": apples, "hearts": hearts,
        "spikes": spikes, "collapsing_platforms": [],
        "moving_platforms": [], "vision_zones": [],
        "enemies": enemies, "boss": None,
        "scarf": [], "tick": 0, "shake": 0,
        "state_name": state, "level": 0, "world": world_width,
        "exit_x": world_width - 100,  # Effectively unreachable
        "checkpoints": [],  # No traditional checkpoints
        "last_checkpoint": 0, "ember_timer": 60, "embers": [],
        "damage_taken": 0, "gems_collected": 0, "kills": 0,
        "gems_total": len(gems),
        "theme": level_gen.theme,
        "prev_theme": level_gen.theme,
        "theme_fade": 0,
        "hero_anim": new_anim("idle"),
        "effects": [], "lava_bubbles": [],
        "victory_t": 0, "defeat_t": 0,
        "start_time": time.time(),
        "elapsed": 0.0,
        "boss_flawless": True,
        "debug": False,
        "replay": replay,
        "replay_mode": replay is not None and len(replay.events) > 0,
        "replay_event_idx": 0,
        "replay_snap_idx": 0,
        "prev_buttons": {},
        # Endless-specific fields
        "endless_mode": True,
        "level_gen": level_gen,
        "high_score": 0,
        "last_max_x": start_x,
        "cam_x": 0,                 # camera follows the player both ways
        "endless_bosses": 0,        # bosses defeated
        "endless_next_boss_kill": ENDLESS_BOSS_INTERVAL,
        "boss_wall_x": None,        # arena barrier while a boss is alive
        "boss_defeat_timer": 0,
        "endless_finished": False,
    }

    # Load high score
    try:
        import json
        import os
        save_dir = os.path.join(os.path.expanduser("~"), ".aladdin_tactics")
        hs_file = os.path.join(save_dir, "endless_highscore.json")
        if os.path.exists(hs_file):
            with open(hs_file, "r") as f:
                data = json.load(f)
                g["high_score"] = data.get("high_score", 0)
    except Exception:
        pass

    return g


# Bosses cycled through during an endless run.
ENDLESS_BOSS_ROSTER = [
    ("Captain of the Guard", 1),
    ("Grand Vizier", 2),
    ("Shadow Archbishop", 3),
    ("Bone Colossus", 2),
    ("Void Sovereign", 3),
]


def _endless_boss_spawn_x(g, desired_x):
    """Return a world-x inside a wide-enough solid ground segment."""
    best = None
    best_dist = float("inf")
    for left, right in sorted(g.get("ground_segments", [])):
        if right - left < 220:
            continue
        cx = max(left + 70, min(desired_x, right - 150))
        dist = abs(cx - desired_x)
        if dist < best_dist:
            best_dist = dist
            best = cx
    return int(best if best is not None else desired_x)


def spawn_endless_boss(g):
    """Spawn the next milestone boss ahead of the player and wall off the arena."""
    idx = g.get("endless_bosses", 0)
    name, phases = ENDLESS_BOSS_ROSTER[idx % len(ENDLESS_BOSS_ROSTER)]
    bx = _endless_boss_spawn_x(g, int(g["p"].x + 520))
    hp = 20 + idx * 9
    boss = {
        "r": pygame.Rect(bx - 45, GROUND - 110, 90, 110),
        "hp": hp, "max_hp": hp,
        "phases": phases,
        "name": name,
        "home_x": bx - 45,
        "facing": -1,
        "state": "idle", "timer": 60, "flash": 0, "phase": 1,
        "teleport_target": None, "teleport_t": 0,
        "anim": new_anim("idle"),
        "rewarded": False, "defeat_t": 0,
    }
    g["boss"] = boss
    g["boss_wall_x"] = int(boss["r"].right + 360)
    g["boss_defeat_timer"] = 0
    spawn_effect(g, "label", boss["r"].centerx, boss["r"].y - 46,
                 life=100, text=f"BOSS: {name.upper()}!")


def update_endless_boss(g):
    """Keep the player inside the boss arena and clear a defeated boss."""
    b = g.get("boss")
    if b is None:
        return
    p = g["p"]
    if b["hp"] > 0:
        wall = g.get("boss_wall_x")
        if wall is not None and p.right > wall:
            p.right = wall
        return

    # The boss is beaten: let the death animation play, then move on.
    g["boss_defeat_timer"] = g.get("boss_defeat_timer", 0) + 1
    if g["boss_defeat_timer"] > 110:
        g["endless_bosses"] = g.get("endless_bosses", 0) + 1
        spawn_effect(g, "label", b["r"].centerx, b["r"].y - 30,
                     life=70, text="BOSS DEFEATED!")
        g["boss"] = None
        g["boss_wall_x"] = None
        g["boss_defeat_timer"] = 0


def update_endless_level(g):
    """Stream chunks, track biomes and run boss encounters.

    The camera follows the player in both directions, so the run supports
    free backtracking.  Chunks are retained for the whole run and each chunk
    remembers its own biome palette.
    """
    if not g.get("endless_mode"):
        return

    level_gen = g["level_gen"]
    p = g["p"]

    # Distance is progress only while moving forward (backtracking does not
    # lose or re-earn distance, and therefore cannot farm score).
    if p.x > g.get("last_max_x", 0):
        level_gen.add_distance(p.x - g["last_max_x"])
        g["last_max_x"] = p.x

    # Camera follows the hero both forward and backward.
    target_cam = p.x - 320  # matches the W // 3 camera offset
    g["cam_x"] = int(target_cam)

    # Spawn every chunk exactly once.  Entities removed by the player (gems,
    # apples, dead enemies) therefore stay removed instead of respawning.
    for chunk in level_gen.chunks:
        if chunk.get("spawned"):
            continue
        chunk["spawned"] = True
        g["enemies"].extend(chunk["enemies"])
        g["gems"].extend(chunk["gems"])
        g["apples_map"].extend(chunk["apples"])
        g["hearts"].extend(chunk["hearts"])

    if g.get("on_ground"):
        level_gen.record_safe_position(p.x, g.get("ground_segments", []),
                                       g.get("spikes", []))

    # keep_behind=True: chunks behind the player stay available for backtracking.
    level_gen.update(g["cam_x"], keep_behind=True)

    # The world keeps growing with the run; the exit portal is never relevant.
    g["world"] = max(g.get("world", 0), level_gen.total_width + 2000)
    g["exit_x"] = g["world"] * 10

    # Rebuild the static geometry from the live chunks.
    g["platforms"] = level_gen.get_all_platforms()
    g["ground_segments"] = level_gen.get_all_ground_segments()
    g["spikes"] = level_gen.get_all_spikes()

    # Only drop entities that are extremely far behind.  This keeps a long
    # run from growing without bound while still allowing generous backtracking.
    prune_x = p.x - 6000
    if prune_x > 0:
        g["enemies"] = [en for en in g["enemies"] if en["r"].right > prune_x]
        g["gems"] = [gm for gm in g["gems"] if gm.right > prune_x]
        g["apples_map"] = [ap for ap in g["apples_map"] if ap.right > prune_x]
        g["hearts"] = [hp for hp in g["hearts"] if hp.right > prune_x]

    # Biome palette: change as the camera crosses into a new chunk biome,
    # with a short cross-fade handled by drawing.draw_world().
    theme_now = level_gen.get_theme_at(int(g["cam_x"] + 480))
    level_gen.theme = theme_now
    if theme_now != g.get("theme"):
        g["prev_theme"] = g.get("theme", theme_now)
        g["theme"] = theme_now
        g["theme_fade"] = ENDLESS_THEME_FADE
        spawn_effect(g, "label", int(p.centerx), p.y - 42,
                     life=100, text=f"~ {theme_label(theme_now).upper()} ~")
    if g.get("theme_fade", 0) > 0:
        g["theme_fade"] -= 1

    update_endless_boss(g)

    # Milestone bosses.  Only one boss can be active at a time.
    if not g.get("boss") and g["kills"] < ENDLESS_KILL_GOAL:
        while g["kills"] >= g.get("endless_next_boss_kill", ENDLESS_BOSS_INTERVAL):
            g["endless_next_boss_kill"] = (
                g.get("endless_next_boss_kill", ENDLESS_BOSS_INTERVAL)
                + ENDLESS_BOSS_INTERVAL
            )
            spawn_endless_boss(g)
            break


def respawn_at_safe_chunk(g):
    p = g["p"]
    lg = g.get("level_gen")
    # Respawn near the player's current area, not behind a camera wall.
    min_x = max(0, int(p.x) - 600) if g.get("endless_mode") else 0
    if lg:
        sx, sy = lg.find_nearest_safe_spot(
            g.get("ground_segments", []),
            g.get("platforms", []),
            g.get("spikes", []),
            min_x=min_x,
        )
    else:
        sx, sy = max(120, min_x), GROUND
    p.x = int(sx)
    p.bottom = int(sy)
    g["vy"] = 0
    g["on_ground"] = True
    g["inv"] = max(g.get("inv", 0), 90)
    g["cam_x"] = p.x - 320


def finish_endless_run(g):
    """Mark the run as won and persist its score/replay."""
    if not g.get("endless_mode"):
        return
    g["endless_finished"] = True
    g["state_name"] = "win"
    g["score"] = g["level_gen"].calculate_score(
        g.get("gems_collected", 0), g.get("kills", 0))
    save_high_score(g)
    replay = g.get("replay")
    if replay and not g.get("replay_mode"):
        replay.finish("win", {
            "score": g["score"],
            "kills": g["kills"],
            "gems": g.get("gems_collected", 0),
            "bosses": g.get("endless_bosses", 0),
            "damage": g.get("damage_taken", 0),
            "endless_mode": True,
        })
        from replay_sys import save_replay
        save_replay(replay)


def save_high_score(g):
    """Save endless mode high score to JSON file."""
    if not g.get("endless_mode"):
        return

    try:
        import json
        import os
        save_dir = os.path.join(os.path.expanduser("~"), ".aladdin_tactics")
        os.makedirs(save_dir, exist_ok=True)
        hs_file = os.path.join(save_dir, "endless_highscore.json")
        score = g["level_gen"].calculate_score(
            g.get("gems_collected", 0), g.get("kills", 0))
        if score > g.get("high_score", 0):
            g["high_score"] = score
            with open(hs_file, "w") as f:
                json.dump({"high_score": score}, f)
    except Exception:
        pass
