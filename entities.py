"""
entities.py — Game-state factories and shared entity helpers.
"""

import random
import time
import pygame

from config import (
    GROUND, GUARD_HP, BAT_HP, MAGE_HP,
    INVULN_FRAMES, COMBO_TIMEOUT,
)
from levels import LEVELS
from anim import new_anim


def clamp(v, a, b):
    return max(a, min(b, v))


def on_floor(g):
    p = g["p"]
    segments = g.get("ground_segments", [(0, g.get("world", 10**9))])
    if p.bottom >= GROUND and any(p.right > left and p.left < right for left, right in segments):
        return True
    for pl in g["platforms"]:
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

    boss = None
    if "boss" in lv:
        b = lv["boss"]
        boss = {
            "r": pygame.Rect(b["x"], b["y"], 90, 110),
            "hp": b["hp"], "max_hp": b["hp"],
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
        "shots": [], "fireballs": [],
        "platforms": platforms, "ground_segments": ground_segments, "gems": gems,
        "apples_map": apples, "hearts": hearts,
        "enemies": enemies, "boss": boss,
        "scarf": [], "tick": 0, "shake": 0,
        "state_name": state, "level": level_idx, "world": lv["world"],
        "exit_x": lv["exit_x"], "checkpoints": list(lv["checkpoints"]),
        "last_checkpoint": 0, "ember_timer": 60, "embers": [],
        "damage_taken": 0, "gems_collected": 0, "kills": 0,
        "gems_total": len(gems),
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
