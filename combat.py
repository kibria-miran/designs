"""
combat.py — Enemy AI, damage functions, hazards and checkpoint logic.
"""

import math
import random
import pygame

from config import (
    GROUND, COMBO_TIMEOUT, INVULN_FRAMES,
    GUARD_TELEGRAPH, MAGE_CHARGE,
    FIREBALL_SPEED, BOSS_FIREBALL_SPEED,
)
from entities import aabb, on_floor
from audio import play
from anim import spawn_effect, new_anim
from save import unlock_achievement, SAVE
from levels import LEVELS


# ---------------------------------------------------------------------------
# Damage helpers
# ---------------------------------------------------------------------------

def damage_enemy(g, en, dmg):
    en["hp"] -= dmg
    en["flash"] = 8
    en["stagger"] = 12 if en["type"] != "guard" else 8
    spawn_effect(g, "hit",    en["r"].centerx, en["r"].centery,       life=18)
    spawn_effect(g, "damage", en["r"].centerx, en["r"].y - 10,         life=30, dmg=dmg)
    play("sword_heavy" if dmg >= 3 else "hit")
    if en["type"] == "guard":
        en["state"] = "stagger"
        en["state_t"] = 0
        en["anim_state"].set("stagger")
    if en["hp"] <= 0:
        if en in g["enemies"]:
            g["enemies"].remove(en)
        base = {"guard": 100, "bat": 75, "mage": 200}[en["type"]]
        mult = min(5, 1 + g["combo"] // 3)
        g["score"]      += base * mult
        g["combo"]      += 1
        g["combo_timer"] = COMBO_TIMEOUT
        g["best_combo"]  = max(g["best_combo"], g["combo"])
        g["kills"]      += 1
        spawn_effect(g, "combo", en["r"].centerx, en["r"].y - 30, life=40, mult=mult)
        play("combo")
        if unlock_achievement("first_blood"):
            play("achievement")


def damage_boss(g, dmg):
    b = g["boss"]
    if b["hp"] <= 0 or b["flash"] > 0:
        return
    b["hp"]  -= dmg
    b["flash"] = 25
    g["shake"] = 6
    b["anim"].set("hurt")
    spawn_effect(g, "hit",    b["r"].centerx, b["r"].centery, life=25)
    spawn_effect(g, "damage", b["r"].centerx, b["r"].y - 10,  life=35, dmg=dmg)
    play("boss")
    if b["hp"] <= 0:
        b["hp"] = 0
        if not b.get("rewarded", False):
            g["score"] += 500 * min(5, 1 + g["combo"] // 3)
            g["combo"] += 1
            g["best_combo"] = max(g["best_combo"], g["combo"])
            b["rewarded"] = True
        b["state"] = "defeated"
        b["anim"].set("die")
        b["defeat_t"] = 0


def damage_player(g):
    if g["inv"] > 0 or g["parry_active"]:
        return
    g["lives"]       -= 1
    g["inv"]          = INVULN_FRAMES
    g["shake"]        = 10
    g["combo"]        = 0
    g["combo_timer"]  = 0
    g["damage_taken"] += 1
    g["boss_flawless"] = False
    g["state"]        = "hurt"
    g["state_t"]      = 0
    g["hero_anim"].set("hurt")
    g["p"].x = max(0, g["p"].x - 120)
    g["vy"]  = -8
    spawn_effect(g, "damage", g["p"].centerx, g["p"].y - 10, life=40, dmg=1)
    play("hurt")


def resolve_parry(g, enemy=None, projectile=None):
    """Resolve a single successful parry once per parry window."""
    if not g.get("parry_active") or g.get("parry_resolved", False):
        return False
    g["parry_resolved"] = True
    g["score"] += 100
    spawn_effect(g, "perfect", g["p"].centerx, g["p"].y - 20, life=30)
    if enemy is not None:
        enemy["stagger"] = max(enemy.get("stagger", 0), 24)
        enemy["state"] = "stagger"
        enemy["state_t"] = 0
        if enemy.get("type") == "bat":
            enemy["state"] = "patrol"
            enemy["dive_cd"] = 90
        elif enemy.get("type") == "mage":
            enemy["state"] = "recover"
            enemy["state_t"] = 0
        if enemy.get("anim_state"):
            enemy["anim_state"].set("stagger")
    if projectile is not None and projectile in g["fireballs"]:
        g["fireballs"].remove(projectile)
    play("perfect")
    return True


# ---------------------------------------------------------------------------
# Enemy dispatchers
# ---------------------------------------------------------------------------

def update_enemies(g, p):
    stealth = g["stealth"] > 0
    for en in g["enemies"][:]:
        if en["flash"] > 0:
            en["flash"] -= 1
        en["anim_state"].update()
        if en["stagger"] > 0:
            en["stagger"] -= 1
            if en["stagger"] <= 0 and en["type"] == "guard":
                en["state"]   = "patrol"
                en["state_t"] = 0
            continue
        if en["type"] == "guard":
            update_guard(g, en, p, stealth)
        elif en["type"] == "bat":
            update_bat(g, en, p, stealth)
        elif en["type"] == "mage":
            update_mage(g, en, p, stealth)


def detect(p, en, stealth):
    dx = abs(p.centerx - en["r"].centerx)
    dy = abs(p.centery - en["r"].centery)
    if stealth:
        dx *= 1.5
        dy *= 1.5
    return dx < 280 and dy < 160


def update_guard(g, en, p, stealth):
    en["anim"] += 1
    if en["state"] in ("patrol", "approach"):
        en["r"].x += int(en["d"] * (1.2 if en["state"] == "patrol" else 1.6) * (0.5 if stealth else 1))
        if en["r"].x > en["hi"]: en["d"] = -1
        if en["r"].x < en["lo"]: en["d"] =  1

    if en["state"] == "patrol":
        en["anim_state"].set("walk")
        if detect(p, en, stealth):
            en["state"]   = "approach"
            en["state_t"] = 0
    elif en["state"] == "approach":
        en["d"] = 1 if p.centerx > en["r"].centerx else -1
        en["anim_state"].set("walk")
        if abs(p.centerx - en["r"].centerx) < 70:
            en["state"]   = "telegraph"
            en["state_t"] = 0
            en["anim_state"].set("telegraph")
    elif en["state"] == "telegraph":
        en["state_t"] += 1
        if en["state_t"] > GUARD_TELEGRAPH:
            en["state"]   = "attack"
            en["state_t"] = 0
            en["anim_state"].set("attack")
            reach = 50
            if en["d"] > 0:
                atk = pygame.Rect(en["r"].right, en["r"].y + 4, reach, en["r"].h - 8)
            else:
                atk = pygame.Rect(en["r"].left - reach, en["r"].y + 4, reach, en["r"].h - 8)
            if aabb(atk, p) and g["inv"] == 0:
                if not resolve_parry(g, en):
                    damage_player(g)
    elif en["state"] == "attack":
        en["state_t"] += 1
        if en["state_t"] > 10:
            en["state"]   = "recover"
            en["state_t"] = 0
    elif en["state"] == "recover":
        en["state_t"] += 1
        if en["state_t"] > 30:
            en["state"]   = "patrol"
            en["state_t"] = 0

    if g["inv"] == 0 and aabb(en["r"], p) and g["state"] != "rolling":
        if not resolve_parry(g, en):
            damage_player(g)


def update_bat(g, en, p, stealth):
    en["anim"] += 1
    if en["dive_cd"] > 0:
        en["dive_cd"] -= 1

    if en["state"] == "patrol":
        en["anim_state"].set("hover")
        en["r"].x += int(en["d"] * 2 * (0.4 if stealth else 1))
        en["r"].y = en["base_y"] + int(math.sin(g["tick"] * 0.1 + en["phase"]) * 40)
        if en["r"].x > en["hi"]: en["d"] = -1
        if en["r"].x < en["lo"]: en["d"] =  1
        if (detect(p, en, stealth) and en["dive_cd"] <= 0 and
                abs(p.centerx - en["r"].centerx) < 160):
            en["state"]    = "dive"
            en["state_t"]  = 0
            en["dive_dir"] = 1 if p.centerx > en["r"].centerx else -1
            en["anim_state"].set("dive")
    elif en["state"] == "dive":
        en["state_t"] += 1
        en["r"].x += 6 * en["dive_dir"]
        en["r"].y += 4
        if en["state_t"] > 30:
            en["state"]   = "patrol"
            en["dive_cd"] = 120
            en["anim_state"].set("hover")

    if g["inv"] == 0 and aabb(en["r"], p) and g["state"] != "rolling":
        if not resolve_parry(g, en):
            damage_player(g)


def update_mage(g, en, p, stealth):
    en["anim"] += 1
    en["r"].x += int(en["d"] * 0.8 * (0.3 if stealth else 1))
    if en["r"].x > en["hi"]: en["d"] = -1
    if en["r"].x < en["lo"]: en["d"] =  1

    if en["state"] == "patrol":
        en["anim_state"].set("walk")
        if en["fire_cd"] > 0:
            en["fire_cd"] -= 1
        if detect(p, en, stealth) and en["fire_cd"] <= 0:
            en["state"]   = "charge"
            en["state_t"] = 0
            en["anim_state"].set("charge")
    elif en["state"] == "charge":
        en["state_t"] += 1
        if en["state_t"] >= MAGE_CHARGE:
            dx_ = p.centerx - en["r"].centerx
            dy_ = p.centery - en["r"].centery
            dist = math.hypot(dx_, dy_) or 1
            g["fireballs"].append({
                "x": en["r"].centerx, "y": en["r"].centery,
                "vx": dx_ / dist * FIREBALL_SPEED,
                "vy": dy_ / dist * FIREBALL_SPEED,
            })
            play("fire")
            en["state"]   = "recover"
            en["state_t"] = 0
            en["anim_state"].set("fire")
            en["fire_cd"] = 120
    elif en["state"] == "recover":
        en["state_t"] += 1
        if en["state_t"] > 30:
            en["state"]   = "patrol"
            en["state_t"] = 0

    if g["inv"] == 0 and aabb(en["r"], p) and g["state"] != "rolling":
        if not resolve_parry(g, en):
            damage_player(g)


def update_fireballs(g, p):
    for fb in g["fireballs"][:]:
        fb["x"] += fb["vx"]
        fb["y"] += fb["vy"]
        fb["vy"] += 0.15
        r = pygame.Rect(int(fb["x"]) - 6, int(fb["y"]) - 6, 12, 12)
        if g["parry_active"] and aabb(r, pygame.Rect(p.centerx - 30, p.y, 60, p.height)):
            resolve_parry(g, projectile=fb)
            spawn_effect(g, "hit", int(fb["x"]), int(fb["y"]), life=20)
            if fb in g["fireballs"]:
                g["fireballs"].remove(fb)
            continue
        if aabb(r, p) and g["inv"] == 0 and g["state"] != "rolling":
            damage_player(g)
            g["fireballs"].remove(fb)
            continue
        if fb["y"] > GROUND or fb["x"] < 0 or fb["x"] > g["world"] or fb["y"] < -50:
            g["fireballs"].remove(fb)


def update_boss(g, p):
    b = g["boss"]
    if not b:
        return
    b["anim"].update()
    if b.get("flash", 0) > 0:
        b["flash"] -= 1
    if b["hp"] <= 0:
        b["defeat_t"] = b.get("defeat_t", 0) + 1
        return
    b["timer"] -= 1
    if b["phase"] == 1 and b["hp"] <= b["max_hp"] // 2:
        b["phase"] = 2

    if b["state"] == "idle":
        b["anim"].set("idle")
        b["facing"] = 1 if p.centerx > b["r"].centerx else -1
        if b["timer"] <= 0:
            b["state"] = "charge"
            b["timer"] = 50
            b["anim"].set("charge")
    elif b["state"] == "charge":
        if b["timer"] <= 0:
            n = 1 if b["phase"] == 1 else 3
            for i in range(n):
                dx_ = p.centerx - b["r"].centerx + (i - n // 2) * 60
                dy_ = p.centery - b["r"].centery
                dist = math.hypot(dx_, dy_) or 1
                g["fireballs"].append({
                    "x": b["r"].centerx, "y": b["r"].centery,
                    "vx": dx_ / dist * BOSS_FIREBALL_SPEED,
                    "vy": dy_ / dist * BOSS_FIREBALL_SPEED,
                })
            play("fire")
            b["state"] = "recover"
            b["timer"] = 60 if b["phase"] == 1 else 40
            b["anim"].set("fire")
    elif b["state"] == "recover":
        if b["timer"] <= 0:
            if b["phase"] == 2 and random.random() < 0.5:
                b["state"] = "teleport"
                b["teleport_t"] = 0
                b["teleport_target"] = random.randint(
                    max(300, int(p.x) - 300),
                    min(g["world"] - 200, int(p.x) + 300))
                b["anim"].set("teleport")
            else:
                b["state"] = "idle"
                b["timer"] = 40 if b["phase"] == 1 else 25
    elif b["state"] == "teleport":
        b["teleport_t"] += 1
        if b["teleport_t"] > 30:
            b["r"].x = b["teleport_target"] - b["r"].w // 2
            b["teleport_target"] = None
            b["state"] = "idle"
            b["timer"] = 20

    if b["hp"] > 0 and aabb(b["r"], p) and g["inv"] == 0:
        if not resolve_parry(g):
            damage_player(g)


def respawn_at_checkpoint(g):
    """Respawn on the nearest safe surface at the activated checkpoint."""
    p = g["p"]
    x = max(0, min(g["world"] - p.w, int(g.get("last_checkpoint", 0))))
    candidates = [pl for pl in g["platforms"] if pl.left - p.w <= x <= pl.right]
    if candidates:
        surface = min(candidates, key=lambda pl: abs(pl.top - (GROUND - 40)))
        p.bottom = surface.top
    else:
        segments = g.get("ground_segments", [(0, g["world"])])
        safe = next(((a, b) for a, b in segments if a <= x <= b), None)
        if safe is None:
            safe = min(segments, key=lambda seg: min(abs(x-seg[0]), abs(x-seg[1])))
            x = max(safe[0], min(x, safe[1] - p.w))
        p.bottom = GROUND
    p.x = x
    g["vy"] = 0
    g["inv"] = INVULN_FRAMES
    g["state"] = "idle"
    g["state_t"] = 0
    g["fall_resolved"] = False
    g["parry_active"] = 0
    g["charging"] = False
    g["charge"] = 0
    g["shots"].clear()
    g["fireballs"].clear()
    spawn_effect(g, "damage", p.centerx, p.y - 20, life=40, dmg=1)
    play("hurt")


def update_hazards(g):
    lv = LEVELS[g["level"]]
    if lv.get("lava"):
        if random.random() < 0.15:
            g["lava_bubbles"].append({
                "x": random.randint(0, g["world"] + 400),
                "y": GROUND + 20,
                "vy": random.uniform(-1.5, -0.8),
                "t": 0, "life": 60,
                "r": random.randint(2, 5),
            })
        for bub in g["lava_bubbles"][:]:
            bub["y"] += bub["vy"]
            bub["t"] += 1
            if bub["t"] >= bub["life"]:
                g["lava_bubbles"].remove(bub)
        g["ember_timer"] -= 1
        if g["ember_timer"] <= 0:
            g["ember_timer"] = 90
            for ex in lv.get("embers", []):
                if abs(g["p"].x - ex) < 960:
                    g["embers"].append([ex, GROUND - 400, 4])
        for em in g["embers"][:]:
            em[1] += em[2]
            em[2] = min(em[2] + 0.3, 12)
            if em[1] >= GROUND - 20:
                g["embers"].remove(em)
                continue
            r = pygame.Rect(int(em[0]) - 4, int(em[1]) - 4, 8, 8)
            if aabb(r, g["p"]) and g["inv"] == 0:
                damage_player(g)
                g["embers"].remove(em)
        if g["p"].top > GROUND + 20 and g.get("fall_resolved", False) is False:
            g["fall_resolved"] = True
            g["lives"] -= 1
            g["damage_taken"] += 1
            g["boss_flawless"] = False
            if g["lives"] > 0:
                respawn_at_checkpoint(g)
        elif g["p"].top <= GROUND:
            g["fall_resolved"] = False


def update_checkpoints(g):
    for cp in g["checkpoints"]:
        if g["p"].x >= cp and cp > g["last_checkpoint"]:
            g["last_checkpoint"] = cp
            g["checkpoint_flash"] = 90
            spawn_effect(g, "checkpoint", cp, GROUND - 32, life=60)
            play("select")
