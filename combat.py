"""
combat.py — Enemy AI, damage functions, hazards and checkpoint logic.
"""

import math
import random
import pygame

from config import (
    GROUND, COMBO_TIMEOUT, INVULN_FRAMES,
    GUARD_TELEGRAPH, BRUTE_TELEGRAPH, MAGE_CHARGE, ARCHER_CHARGE,
    FIREBALL_SPEED, ARROW_SPEED, BOSS_FIREBALL_SPEED,
    SHADOW_TELEGRAPH, WRAITH_DIVE_CD, SHADOW_MAGE_CHARGE,
    BONE_ARCHER_CHARGE, BONE_MAGE_CHARGE, BONE_BRUTE_TELEGRAPH,
    VOID_WALKER_TELEPORT_CD, VOID_MAGE_CHARGE, VOID_BRUTE_TELEGRAPH,
)
from entities import aabb, on_floor, make_enemy, clamp, respawn_at_safe_chunk
from audio import play
from anim import spawn_effect, new_anim
from save import unlock_achievement, SAVE
from levels import LEVELS


# ---------------------------------------------------------------------------
# Damage helpers
# ---------------------------------------------------------------------------

def damage_enemy(g, en, dmg):
    # Brute-type enemies require charged attacks (dmg >= 2)
    is_brute_type = en["type"] in ("brute", "shadow_brute", "bone_brute", "void_brute")
    if is_brute_type and dmg < 2 and en.get("stagger", 0) <= 0:
        en["flash"] = 4
        play("block")
        spawn_effect(g, "label", en["r"].centerx, en["r"].y - 16, life=30, text="CHARGE!")
        return

    # Phased enemies can't be damaged (except in moonlight for shadow enemies)
    if en.get("phased", False):
        # Check if shadow enemy in moonlight
        if en["type"] in ("shadow_guard", "shadow_mage", "shadow_brute"):
            in_moonlight = False
            for vz in g.get("vision_zones", ()):
                if vz.get("kind") == "moonlight":
                    if math.hypot(en["r"].centerx - vz["x"], en["r"].centery - vz["y"]) <= vz["radius"]:
                        in_moonlight = True
                        break
            if not in_moonlight:
                play("block")
                spawn_effect(g, "label", en["r"].centerx, en["r"].y - 16, life=30, text="PHASED!")
                return
        elif en["type"] == "wraith":
            in_moonlight = False
            for vz in g.get("vision_zones", ()):
                if vz.get("kind") == "moonlight":
                    if math.hypot(en["r"].centerx - vz["x"], en["r"].centery - vz["y"]) <= vz["radius"]:
                        in_moonlight = True
                        break
            if not in_moonlight:
                play("block")
                spawn_effect(g, "label", en["r"].centerx, en["r"].y - 16, life=30, text="INTANGIBLE!")
                return
        elif en["type"] == "void_walker" and en.get("blink_timer", 0) > 0:
            play("block")
            spawn_effect(g, "label", en["r"].centerx, en["r"].y - 16, life=30, text="BLINKING!")
            return

    # Blinking void walker can't be hit
    if en["type"] == "void_walker" and en.get("blink_timer", 0) > 0:
        play("block")
        return

    en["hp"] -= dmg
    en["flash"] = 8
    en["stagger"] = 24 if is_brute_type else (12 if en["type"] not in ("guard", "shadow_guard", "skeleton") else 8)
    spawn_effect(g, "hit",    en["r"].centerx, en["r"].centery,       life=18)
    spawn_effect(g, "damage", en["r"].centerx, en["r"].y - 10,         life=30, dmg=dmg)
    play("sword_heavy" if dmg >= 3 else "hit")
    if en["type"] in ("guard", "brute", "shadow_guard", "shadow_brute", "skeleton", "bone_brute", "void_walker", "void_brute"):
        en["state"] = "stagger"
        en["state_t"] = 0
        en["anim_state"].set("stagger")

    if en["hp"] <= 0:
        # Check for reforming enemies (bone wastes)
        if en["type"] in ("skeleton", "bone_archer", "bone_mage", "bone_brute") and not en.get("reforming", False):
            # Reform unless killed with charged attack (dmg >= 2)
            if dmg < 2:
                en["hp"] = en["max_hp"]
                en["reforming"] = True
                en["reform_timer"] = 120
                en["state"] = "reform"
                en["state_t"] = 0
                en["anim_state"].set("reform")
                spawn_effect(g, "label", en["r"].centerx, en["r"].y - 16, life=40, text="REFORMING...")
                play("block")
                return

        if en in g["enemies"]:
            g["enemies"].remove(en)
        base = {
            "guard": 100, "bat": 75, "mage": 200, "archer": 150, "brute": 250,
            "shadow_guard": 150, "wraith": 120, "shadow_mage": 300, "shadow_brute": 400,
            "skeleton": 120, "bone_archer": 180, "bone_mage": 250, "bone_brute": 350,
            "void_walker": 200, "void_mage": 350, "void_brute": 500,
        }.get(en["type"], 100)
        mult = min(5, 1 + g["combo"] // 3)
        g["score"]      += base * mult
        g["combo"]      += 1
        g["combo_timer"] = COMBO_TIMEOUT
        g["best_combo"]  = max(g["best_combo"], g["combo"])
        g["kills"]      += 1
        if g.get("endless_mode") and g.get("level_gen"):
            g["level_gen"].add_kill()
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
    if g.get("shield_guard"):
        g["inv"] = 25
        g["shake"] = 3
        play("block")
        spawn_effect(g, "label", g["p"].centerx, g["p"].y - 18, life=28, text="SHIELD RESIST!")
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


def resolve_parry(g, enemy=None, projectile=None, boss_hit=False):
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
        elif enemy.get("type") in ("mage", "archer"):
            enemy["state"] = "recover"
            enemy["state_t"] = 0
        if enemy.get("anim_state"):
            enemy["anim_state"].set("stagger")
    if boss_hit and g.get("boss") and g["boss"]["hp"] > 0:
        b = g["boss"]
        b["state"] = "stagger"
        b["timer"] = 50
        b["anim"].set("stagger")
        spawn_effect(g, "label", b["r"].centerx, b["r"].y - 16, life=35, text="STAGGERED!")
    if projectile is not None:
        if not projectile.get("reflected", False):
            projectile["reflected"] = True
            projectile["gravity"] = 0.0
            # Aim reflected projectile back toward nearest enemy/boss in front, else reverse velocity
            target = None
            best_dist = 540
            for en in g["enemies"]:
                d = math.hypot(en["r"].centerx - projectile["x"], en["r"].centery - projectile["y"])
                if d < best_dist and (en["r"].centerx - g["p"].centerx) * g["face"] >= -40:
                    best_dist = d
                    target = (en["r"].centerx, en["r"].centery)
            if target is None and g.get("boss") and g["boss"]["hp"] > 0:
                b = g["boss"]
                d = math.hypot(b["r"].centerx - projectile["x"], b["r"].centery - projectile["y"])
                if d < 640:
                    target = (b["r"].centerx, b["r"].centery)
            speed = max(6.5, math.hypot(projectile["vx"], projectile["vy"]) * 1.4)
            if target is not None:
                dx_ = target[0] - projectile["x"]
                dy_ = target[1] - projectile["y"]
                dist = math.hypot(dx_, dy_) or 1
                projectile["vx"] = dx_ / dist * speed
                projectile["vy"] = dy_ / dist * speed
            else:
                projectile["vx"] = -projectile["vx"] * 1.4
                projectile["vy"] = -projectile["vy"] * 0.4
            play("reflect")
            return True
        elif projectile in g["fireballs"]:
            g["fireballs"].remove(projectile)
    play("perfect")
    return True


# ---------------------------------------------------------------------------
# Stealth / vision helpers
# ---------------------------------------------------------------------------

def in_lantern_light(g, p):
    """Return True if the player stands inside a bright lantern light zone."""
    px, py = p.centerx, p.centery
    for vz in g.get("vision_zones", ()):
        if "radius" in vz:
            if math.hypot(px - vz["x"], py - vz["y"]) <= vz["radius"]:
                return True
        elif "w" in vz and "h" in vz:
            if pygame.Rect(vz["x"], vz["y"], vz["w"], vz["h"]).collidepoint(px, py):
                return True
    return False


def player_hidden(g, p):
    """Return True if player is cloaked in stealth and outside lantern light."""
    return g.get("stealth", 0) > 0 and not in_lantern_light(g, p)


def in_vision_cone(en, p):
    """Return True if player stands inside a guard's forward vision cone."""
    dx = (p.centerx - en["r"].centerx) * en["d"]
    if dx < -10 or dx > 220:
        return False
    half_h = 20 + (dx / 220.0) * 44
    return abs(p.centery - en["r"].centery) <= half_h


def trigger_alarm(g, source_x):
    """Raise the bazaar alarm and spawn extra guards if not already raised."""
    if not g.get("alarm", False):
        g["alarm"] = True
        g["alarm_timer"] = 240
        play("alarm")
        spawn_effect(g, "label", g["p"].centerx, g["p"].y - 26, life=55, text="ALARM!")
    if not g.get("alarm_spawned", False):
        g["alarm_spawned"] = True
        for offset in (220, -200):
            gx = clamp(int(source_x + offset), 60, g["world"] - 80)
            g["enemies"].append(make_enemy({
                "type": "guard",
                "x": gx,
                "y": GROUND - 48,
                "lo": max(40, gx - 160),
                "hi": min(g["world"] - 60, gx + 160),
            }))


# ---------------------------------------------------------------------------
# Enemy dispatchers
# ---------------------------------------------------------------------------

def update_enemies(g, p):
    stealth = player_hidden(g, p)
    for en in g["enemies"][:]:
        if en["flash"] > 0:
            en["flash"] -= 1
        en["anim_state"].update()
        if en["stagger"] > 0:
            en["stagger"] -= 1
            if en["stagger"] <= 0 and en["type"] in ("guard", "brute", "shadow_guard", "shadow_brute", "skeleton", "bone_brute", "void_walker", "void_brute"):
                en["state"]   = "patrol"
                en["state_t"] = 0
            continue
        # Once an enemy sees the hero, it stays alerted and pursues regardless of distance
        if not en.get("alerted") and detect(p, en, stealth) and not (g.get("stealth_level") and stealth):
            en["alerted"] = True
        if g.get("endless_mode") and not en.get("alerted"):
            dx = abs(p.centerx - en["r"].centerx)
            if dx < 2400 and abs(p.centery - en["r"].centery) < 700:
                en["alerted"] = True
        if en["type"] == "guard":
            update_guard(g, en, p, stealth)
        elif en["type"] == "bat":
            update_bat(g, en, p, stealth)
        elif en["type"] == "mage":
            update_mage(g, en, p, stealth)
        elif en["type"] == "archer":
            update_archer(g, en, p, stealth)
        elif en["type"] == "brute":
            update_brute(g, en, p, stealth)
        # Shadow Realm
        elif en["type"] == "shadow_guard":
            update_shadow_guard(g, en, p, stealth)
        elif en["type"] == "wraith":
            update_wraith(g, en, p, stealth)
        elif en["type"] == "shadow_mage":
            update_shadow_mage(g, en, p, stealth)
        elif en["type"] == "shadow_brute":
            update_shadow_brute(g, en, p, stealth)
        # Bone Wastes
        elif en["type"] == "skeleton":
            update_skeleton(g, en, p, stealth)
        elif en["type"] == "bone_archer":
            update_bone_archer(g, en, p, stealth)
        elif en["type"] == "bone_mage":
            update_bone_mage(g, en, p, stealth)
        elif en["type"] == "bone_brute":
            update_bone_brute(g, en, p, stealth)
        # Void Between
        elif en["type"] == "void_walker":
            update_void_walker(g, en, p, stealth)
        elif en["type"] == "void_mage":
            update_void_mage(g, en, p, stealth)
        elif en["type"] == "void_brute":
            update_void_brute(g, en, p, stealth)


def detect(p, en, stealth):
    dx = abs(p.centerx - en["r"].centerx)
    dy = abs(p.centery - en["r"].centery)
    if stealth:
        dx *= 1.5
        dy *= 1.5
    return dx < 280 and dy < 160


# ---------------------------------------------------------------------------
# Chase helpers — once an enemy notices the hero it stays alert and pursues.
# ---------------------------------------------------------------------------

def _can_chase(g, stealth):
    """Hidden heroes (stealth level + cloak) are not pursued."""
    return not (g.get("stealth_level") and stealth)


def _ground_supported(g, x):
    return any(left <= x <= right for left, right in g.get("ground_segments", []))


def _chase_horizontal(g, en, p, speed, stop=36):
    """Chase the hero at boosted speed, jumping onto higher platforms and dropping down when needed."""
    dx = p.centerx - en["r"].centerx
    dy = p.centery - en["r"].centery
    d = 1 if dx > 0 else -1
    en["d"] = d

    # Jump onto platforms when player is above or a platform sits ahead
    on_surface = en.get("vy", 0) == 0 and (
        en["r"].bottom >= GROUND - 2
        or any(abs(en["r"].bottom - plat.top) <= 6 and plat.left - 12 <= en["r"].centerx <= plat.right + 12 for plat in g.get("platforms", []))
    )
    jump_cd = en.get("jump_cd", 0)
    if jump_cd > 0:
        en["jump_cd"] = jump_cd - 1

    platform_ahead = any(
        plat.top < en["r"].bottom - 12
        and en["r"].bottom - plat.top <= 170
        and abs(plat.centerx - en["r"].centerx) <= 220
        for plat in g.get("platforms", [])
    )
    if on_surface and jump_cd == 0 and (dy < -28 or platform_ahead):
        en["vy"] = -12.5
        en["jump_cd"] = 28

    # Drop through a one-way platform if hero is well below
    if dy > 45 and en["r"].bottom < GROUND - 6:
        en["r"].y += 6

    # Apply enemy vertical velocity & land on platforms or ground
    if en.get("vy", 0) != 0 or en["r"].bottom < GROUND:
        en["vy"] = min(14.0, en.get("vy", 0) + 0.65)
        prev_bottom = en["r"].bottom
        en["r"].y += int(round(en["vy"]))
        landed = False
        if en["vy"] >= 0:
            for plat in g.get("platforms", []):
                if (
                    prev_bottom <= plat.top + 8
                    and en["r"].bottom >= plat.top
                    and en["r"].right > plat.left + 4
                    and en["r"].left < plat.right - 4
                ):
                    en["r"].bottom = plat.top
                    en["vy"] = 0
                    landed = True
                    break
        if not landed and en["r"].bottom >= GROUND:
            en["r"].bottom = GROUND
            en["vy"] = 0

    if abs(dx) <= stop:
        return True

    boosted = speed * 1.75
    step = max(2, int(round(boosted)))
    nx = en["r"].centerx + d * step
    if nx < 0 or nx > g.get("world", 10 ** 9):
        return True
    if not g.get("endless_mode") and en["r"].bottom >= GROUND - 4 and not _ground_supported(g, nx + d * step):
        return True
    en["r"].x = nx
    return True


def _chase_keep_distance(g, en, p, speed, near, far):
    """Approach until within *far*, retreat if closer than *near*.
    In endless mode, always advance toward the hero when beyond *near*."""
    dx = p.centerx - en["r"].centerx
    adx = abs(dx)
    if adx < near:
        d = -1 if dx > 0 else 1
    elif adx > far or g.get("endless_mode"):
        d = 1 if dx > 0 else -1
    else:
        en["d"] = 1 if dx > 0 else -1
        return False
    en["d"] = d
    step = max(1, int(round(speed)))
    nx = en["r"].centerx + d * step * 2
    if nx < 0 or nx > g.get("world", 10 ** 9):
        return False
    if (not g.get("endless_mode")
            and en["r"].bottom >= GROUND - 4
            and not _ground_supported(g, nx)):
        return False
    en["r"].x += d * step
    return True


def update_guard(g, en, p, stealth):
    en["anim"] += 1
    if en["state"] in ("patrol", "approach"):
        if en.get("alerted") and _can_chase(g, stealth):
            chase_speed = (1.9 if en["state"] == "patrol" else 2.3) * (0.55 if stealth else 1)
            _chase_horizontal(g, en, p, chase_speed)
        else:
            en["r"].x += int(en["d"] * (1.2 if en["state"] == "patrol" else 1.6) * (0.5 if stealth else 1))
            if en["r"].x > en["hi"]: en["d"] = -1
            if en["r"].x < en["lo"]: en["d"] =  1

    if en["state"] == "patrol":
        en["anim_state"].set("walk")
        if g.get("stealth_level") and not stealth and in_vision_cone(en, p):
            trigger_alarm(g, en["r"].x)
            en["alerted"] = True
            en["state"] = "approach"
            en["state_t"] = 0
        elif detect(p, en, stealth) and not (g.get("stealth_level") and stealth):
            en["alerted"] = True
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
        if en.get("alerted") and _can_chase(g, stealth):
            # Fly toward the hero's current position instead of hovering.
            dx = p.centerx - en["r"].centerx
            en["d"] = 1 if dx > 0 else -1
            en["r"].x += int(en["d"] * 2.2 * (0.5 if stealth else 1))
            target_y = p.centery - 46
            dy = target_y - en["r"].y
            en["r"].y += int(max(-3, min(3, dy * 0.12)))
            en["base_y"] = en["r"].y
        else:
            en["r"].x += int(en["d"] * 2 * (0.4 if stealth else 1))
            en["r"].y = en["base_y"] + int(math.sin(g["tick"] * 0.1 + en["phase"]) * 40)
            if en["r"].x > en["hi"]: en["d"] = -1
            if en["r"].x < en["lo"]: en["d"] =  1
        if ((detect(p, en, stealth) or (en.get("alerted") and _can_chase(g, stealth)))
                and en["dive_cd"] <= 0
                and abs(p.centerx - en["r"].centerx) < 160):
            en["alerted"] = True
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
    if en.get("alerted") and _can_chase(g, stealth):
        _chase_keep_distance(g, en, p, 0.9 * (0.5 if stealth else 1), near=150, far=520)
    else:
        en["r"].x += int(en["d"] * 0.8 * (0.3 if stealth else 1))
        if en["r"].x > en["hi"]: en["d"] = -1
        if en["r"].x < en["lo"]: en["d"] =  1

    if en["state"] == "patrol":
        en["anim_state"].set("walk")
        if en["fire_cd"] > 0:
            en["fire_cd"] -= 1
        if (detect(p, en, stealth) or (en.get("alerted") and _can_chase(g, stealth))) and en["fire_cd"] <= 0:
            en["alerted"] = True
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


def update_archer(g, en, p, stealth):
    en["anim"] += 1
    if en["state"] == "patrol":
        if en.get("alerted") and _can_chase(g, stealth):
            _chase_keep_distance(g, en, p, 1.0 * (0.5 if stealth else 1), near=170, far=560)
        else:
            en["r"].x += int(en["d"] * 0.9 * (0.4 if stealth else 1))
            if en["r"].x > en["hi"]: en["d"] = -1
            if en["r"].x < en["lo"]: en["d"] =  1
        en["anim_state"].set("walk")
        if en["fire_cd"] > 0:
            en["fire_cd"] -= 1
        dx = abs(p.centerx - en["r"].centerx)
        dy = abs(p.centery - en["r"].centery)
        in_range = (dx < (220 if stealth else 440)) and dy < 190
        if (in_range or (en.get("alerted") and _can_chase(g, stealth) and dx < 620 and dy < 220)) and en["fire_cd"] <= 0:
            en["alerted"] = True
            en["d"] = 1 if p.centerx > en["r"].centerx else -1
            en["state"] = "charge"
            en["state_t"] = 0
            en["anim_state"].set("charge")
    elif en["state"] == "charge":
        en["d"] = 1 if p.centerx > en["r"].centerx else -1
        en["state_t"] += 1
        if en["state_t"] >= ARCHER_CHARGE:
            dx_ = p.centerx - en["r"].centerx
            dy_ = (p.centery - 8) - en["r"].centery
            dist = math.hypot(dx_, dy_) or 1
            g["fireballs"].append({
                "kind": "arrow",
                "x": en["r"].centerx, "y": en["r"].centery - 6,
                "vx": dx_ / dist * ARROW_SPEED,
                "vy": dy_ / dist * ARROW_SPEED,
                "gravity": 0.03,
            })
            play("arrow")
            en["state"] = "recover"
            en["state_t"] = 0
            en["anim_state"].set("fire")
            en["fire_cd"] = 105
    elif en["state"] == "recover":
        en["state_t"] += 1
        if en["state_t"] > 24:
            en["state"] = "patrol"
            en["state_t"] = 0

    if g["inv"] == 0 and aabb(en["r"], p) and g["state"] != "rolling":
        if not resolve_parry(g, en):
            damage_player(g)


def update_brute(g, en, p, stealth):
    en["anim"] += 1
    if en["state"] in ("patrol", "approach"):
        if en.get("alerted") and _can_chase(g, stealth):
            chase_speed = (1.5 if en["state"] == "patrol" else 1.9) * (0.55 if stealth else 1)
            _chase_horizontal(g, en, p, chase_speed)
        else:
            en["r"].x += int(en["d"] * (0.9 if en["state"] == "patrol" else 1.25) * (0.5 if stealth else 1))
            if en["r"].x > en["hi"]: en["d"] = -1
            if en["r"].x < en["lo"]: en["d"] =  1

    if en["state"] == "patrol":
        en["anim_state"].set("walk")
        if detect(p, en, stealth):
            en["alerted"] = True
            en["state"] = "approach"
            en["state_t"] = 0
    elif en["state"] == "approach":
        en["d"] = 1 if p.centerx > en["r"].centerx else -1
        en["anim_state"].set("walk")
        if abs(p.centerx - en["r"].centerx) < 82:
            en["state"] = "telegraph"
            en["state_t"] = 0
            en["anim_state"].set("telegraph")
    elif en["state"] == "telegraph":
        en["state_t"] += 1
        if en["state_t"] > BRUTE_TELEGRAPH:
            en["state"] = "attack"
            en["state_t"] = 0
            en["anim_state"].set("attack")
            reach = 58
            atk = pygame.Rect(
                en["r"].right if en["d"] > 0 else en["r"].left - reach,
                en["r"].y + 4, reach, en["r"].h - 8,
            )
            if aabb(atk, p) and g["inv"] == 0:
                if not resolve_parry(g, en):
                    damage_player(g)
    elif en["state"] == "attack":
        en["state_t"] += 1
        if en["state_t"] > 12:
            en["state"] = "recover"
            en["state_t"] = 0
    elif en["state"] == "recover":
        en["state_t"] += 1
        if en["state_t"] > 36:
            en["state"] = "patrol"
            en["state_t"] = 0

    if g["inv"] == 0 and aabb(en["r"], p) and g["state"] != "rolling":
        if not resolve_parry(g, en):
            damage_player(g)


# =============================================================================
# SHADOW REALM ENEMIES
# =============================================================================

def update_shadow_guard(g, en, p, stealth):
    """Shadow guards phase through walls when not in moonlight."""
    en["anim"] += 1

    # Phasing mechanic: in moonlight = solid, in darkness = phased (pass through)
    in_moonlight = False
    for vz in g.get("vision_zones", ()):
        if vz.get("kind") == "moonlight":
            if math.hypot(en["r"].centerx - vz["x"], en["r"].centery - vz["y"]) <= vz["radius"]:
                in_moonlight = True
                break

    if in_moonlight:
        en["phased"] = False
        en["phase_timer"] = 0
    else:
        if en["phase_timer"] > 60:
            en["phased"] = True
        en["phase_timer"] += 1

    # Movement (phased enemies move faster)
    speed_mult = 1.5 if en["phased"] else 1.0
    if en["state"] in ("patrol", "approach"):
        en["r"].x += int(en["d"] * (1.2 if en["state"] == "patrol" else 1.6) * speed_mult * (0.5 if stealth else 1))
        if en["r"].x > en["hi"]: en["d"] = -1
        if en["r"].x < en["lo"]: en["d"] =  1

    if en["state"] == "patrol":
        en["anim_state"].set("walk" if not en["phased"] else "phase")
        if detect(p, en, stealth) and not (g.get("stealth_level") and stealth):
            en["state"] = "approach"
            en["state_t"] = 0
    elif en["state"] == "approach":
        en["d"] = 1 if p.centerx > en["r"].centerx else -1
        en["anim_state"].set("walk" if not en["phased"] else "phase")
        if abs(p.centerx - en["r"].centerx) < 70:
            en["state"] = "telegraph"
            en["state_t"] = 0
            en["anim_state"].set("telegraph")
    elif en["state"] == "telegraph":
        en["state_t"] += 1
        if en["state_t"] > SHADOW_TELEGRAPH:
            en["state"] = "attack"
            en["state_t"] = 0
            en["anim_state"].set("attack")
            reach = 52
            atk = pygame.Rect(
                en["r"].right if en["d"] > 0 else en["r"].left - reach,
                en["r"].y + 4, reach, en["r"].h - 8,
            )
            # Phased enemies can't be parried normally, only in moonlight
            if aabb(atk, p) and g["inv"] == 0:
                if not en["phased"] and not resolve_parry(g, en):
                    damage_player(g)
                elif en["phased"]:
                    damage_player(g)
    elif en["state"] == "attack":
        en["state_t"] += 1
        if en["state_t"] > 10:
            en["state"] = "recover"
            en["state_t"] = 0
    elif en["state"] == "recover":
        en["state_t"] += 1
        if en["state_t"] > 30:
            en["state"] = "patrol"
            en["state_t"] = 0

    if g["inv"] == 0 and aabb(en["r"], p) and g["state"] != "rolling":
        if en["phased"]:
            damage_player(g)
        elif not resolve_parry(g, en):
            damage_player(g)


def update_wraith(g, en, p, stealth):
    """Wraiths: flying, phase through everything, dive attack."""
    en["anim"] += 1
    if en["dive_cd"] > 0:
        en["dive_cd"] -= 1

    # Wraiths are always phased (ghostly)
    en["phased"] = True

    if en["state"] == "patrol":
        en["anim_state"].set("hover")
        en["r"].x += int(en["d"] * 2.5 * (0.4 if stealth else 1))
        en["r"].y = en["base_y"] + int(math.sin(g["tick"] * 0.08 + en["phase"]) * 50)
        if en["r"].x > en["hi"]: en["d"] = -1
        if en["r"].x < en["lo"]: en["d"] =  1
        if (detect(p, en, stealth) and en["dive_cd"] <= 0 and
                abs(p.centerx - en["r"].centerx) < 200):
            en["state"] = "dive"
            en["state_t"] = 0
            en["dive_dir"] = 1 if p.centerx > en["r"].centerx else -1
            en["anim_state"].set("dive")
    elif en["state"] == "dive":
        en["state_t"] += 1
        en["r"].x += 10 * en["dive_dir"]
        en["r"].y += 6
        if en["state_t"] > 40:
            en["state"] = "patrol"
            en["dive_cd"] = WRAITH_DIVE_CD
            en["anim_state"].set("hover")

    # Wraiths damage on touch, can only be hit in moonlight
    in_moonlight = False
    for vz in g.get("vision_zones", ()):
        if vz.get("kind") == "moonlight":
            if math.hypot(en["r"].centerx - vz["x"], en["r"].centery - vz["y"]) <= vz["radius"]:
                in_moonlight = True
                break

    if g["inv"] == 0 and aabb(en["r"], p) and g["state"] != "rolling":
        if in_moonlight and not resolve_parry(g, en):
            damage_player(g)
        elif not in_moonlight:
            damage_player(g)


def update_shadow_mage(g, en, p, stealth):
    """Shadow mages: fire shadow bolts, phase in/out."""
    en["anim"] += 1
    en["r"].x += int(en["d"] * 0.8 * (0.3 if stealth else 1))
    if en["r"].x > en["hi"]: en["d"] = -1
    if en["r"].x < en["lo"]: en["d"] =  1

    # Phasing like shadow guards
    in_moonlight = False
    for vz in g.get("vision_zones", ()):
        if vz.get("kind") == "moonlight":
            if math.hypot(en["r"].centerx - vz["x"], en["r"].centery - vz["y"]) <= vz["radius"]:
                in_moonlight = True
                break

    if in_moonlight:
        en["phased"] = False
    else:
        en["phased"] = True

    if en["state"] == "patrol":
        en["anim_state"].set("walk" if not en["phased"] else "phase")
        if en["fire_cd"] > 0:
            en["fire_cd"] -= 1
        if detect(p, en, stealth) and en["fire_cd"] <= 0:
            en["state"] = "charge"
            en["state_t"] = 0
            en["anim_state"].set("charge")
    elif en["state"] == "charge":
        en["state_t"] += 1
        if en["state_t"] >= SHADOW_MAGE_CHARGE:
            dx_ = p.centerx - en["r"].centerx
            dy_ = p.centery - en["r"].centery
            dist = math.hypot(dx_, dy_) or 1
            g["fireballs"].append({
                "x": en["r"].centerx, "y": en["r"].centery,
                "vx": dx_ / dist * FIREBALL_SPEED,
                "vy": dy_ / dist * FIREBALL_SPEED,
                "kind": "shadow_bolt",
            })
            play("fire")
            en["state"] = "recover"
            en["state_t"] = 0
            en["anim_state"].set("fire")
            en["fire_cd"] = 100
    elif en["state"] == "recover":
        en["state_t"] += 1
        if en["state_t"] > 30:
            en["state"] = "patrol"
            en["state_t"] = 0

    if g["inv"] == 0 and aabb(en["r"], p) and g["state"] != "rolling":
        if en["phased"]:
            damage_player(g)
        elif not resolve_parry(g, en):
            damage_player(g)


def update_shadow_brute(g, en, p, stealth):
    """Shadow brute: massive, phases, requires charged attack."""
    en["anim"] += 1

    # Phasing
    in_moonlight = False
    for vz in g.get("vision_zones", ()):
        if vz.get("kind") == "moonlight":
            if math.hypot(en["r"].centerx - vz["x"], en["r"].centery - vz["y"]) <= vz["radius"]:
                in_moonlight = True
                break

    if in_moonlight:
        en["phased"] = False
    else:
        en["phased"] = True

    speed_mult = 1.3 if en["phased"] else 1.0
    if en["state"] in ("patrol", "approach"):
        en["r"].x += int(en["d"] * (0.9 if en["state"] == "patrol" else 1.25) * speed_mult * (0.5 if stealth else 1))
        if en["r"].x > en["hi"]: en["d"] = -1
        if en["r"].x < en["lo"]: en["d"] =  1

    if en["state"] == "patrol":
        en["anim_state"].set("walk" if not en["phased"] else "phase")
        if detect(p, en, stealth):
            en["state"] = "approach"
            en["state_t"] = 0
    elif en["state"] == "approach":
        en["d"] = 1 if p.centerx > en["r"].centerx else -1
        en["anim_state"].set("walk" if not en["phased"] else "phase")
        if abs(p.centerx - en["r"].centerx) < 90:
            en["state"] = "telegraph"
            en["state_t"] = 0
            en["anim_state"].set("telegraph")
    elif en["state"] == "telegraph":
        en["state_t"] += 1
        if en["state_t"] > BRUTE_TELEGRAPH:
            en["state"] = "attack"
            en["state_t"] = 0
            en["anim_state"].set("attack")
            reach = 65
            atk = pygame.Rect(
                en["r"].right if en["d"] > 0 else en["r"].left - reach,
                en["r"].y + 4, reach, en["r"].h - 8,
            )
            if aabb(atk, p) and g["inv"] == 0:
                if en["phased"]:
                    damage_player(g)
                elif not resolve_parry(g, en):
                    damage_player(g)
    elif en["state"] == "attack":
        en["state_t"] += 1
        if en["state_t"] > 14:
            en["state"] = "recover"
            en["state_t"] = 0
    elif en["state"] == "recover":
        en["state_t"] += 1
        if en["state_t"] > 40:
            en["state"] = "patrol"
            en["state_t"] = 0

    if g["inv"] == 0 and aabb(en["r"], p) and g["state"] != "rolling":
        if en["phased"]:
            damage_player(g)
        elif not resolve_parry(g, en):
            damage_player(g)


# =============================================================================
# BONE WASTES ENEMIES
# =============================================================================

def update_skeleton(g, en, p, stealth):
    """Skeleton: reforms after death unless shattered by charged attack."""
    en["anim"] += 1
    if en["state"] in ("patrol", "approach"):
        en["r"].x += int(en["d"] * (1.2 if en["state"] == "patrol" else 1.6) * (0.5 if stealth else 1))
        if en["r"].x > en["hi"]: en["d"] = -1
        if en["r"].x < en["lo"]: en["d"] =  1

    if en["state"] == "patrol":
        en["anim_state"].set("walk")
        if detect(p, en, stealth) and not (g.get("stealth_level") and stealth):
            en["state"] = "approach"
            en["state_t"] = 0
    elif en["state"] == "approach":
        en["d"] = 1 if p.centerx > en["r"].centerx else -1
        en["anim_state"].set("walk")
        if abs(p.centerx - en["r"].centerx) < 70:
            en["state"] = "telegraph"
            en["state_t"] = 0
            en["anim_state"].set("telegraph")
    elif en["state"] == "telegraph":
        en["state_t"] += 1
        if en["state_t"] > GUARD_TELEGRAPH:
            en["state"] = "attack"
            en["state_t"] = 0
            en["anim_state"].set("attack")
            reach = 50
            atk = pygame.Rect(
                en["r"].right if en["d"] > 0 else en["r"].left - reach,
                en["r"].y + 4, reach, en["r"].h - 8,
            )
            if aabb(atk, p) and g["inv"] == 0:
                if not resolve_parry(g, en):
                    damage_player(g)
    elif en["state"] == "attack":
        en["state_t"] += 1
        if en["state_t"] > 10:
            en["state"] = "recover"
            en["state_t"] = 0
    elif en["state"] == "recover":
        en["state_t"] += 1
        if en["state_t"] > 30:
            en["state"] = "patrol"
            en["state_t"] = 0

    # Reforming logic handled in damage_enemy
    if g["inv"] == 0 and aabb(en["r"], p) and g["state"] != "rolling":
        if not resolve_parry(g, en):
            damage_player(g)


def update_bone_archer(g, en, p, stealth):
    """Bone archer: fires bone arrows, reforms."""
    en["anim"] += 1
    if en["state"] == "patrol":
        en["r"].x += int(en["d"] * 0.9 * (0.4 if stealth else 1))
        if en["r"].x > en["hi"]: en["d"] = -1
        if en["r"].x < en["lo"]: en["d"] =  1
        en["anim_state"].set("walk")
        if en["fire_cd"] > 0:
            en["fire_cd"] -= 1
        dx = abs(p.centerx - en["r"].centerx)
        dy = abs(p.centery - en["r"].centery)
        in_range = (dx < (220 if stealth else 440)) and dy < 190
        if in_range and en["fire_cd"] <= 0:
            en["d"] = 1 if p.centerx > en["r"].centerx else -1
            en["state"] = "charge"
            en["state_t"] = 0
            en["anim_state"].set("charge")
    elif en["state"] == "charge":
        en["d"] = 1 if p.centerx > en["r"].centerx else -1
        en["state_t"] += 1
        if en["state_t"] >= BONE_ARCHER_CHARGE:
            dx_ = p.centerx - en["r"].centerx
            dy_ = (p.centery - 8) - en["r"].centery
            dist = math.hypot(dx_, dy_) or 1
            g["fireballs"].append({
                "kind": "bone_arrow",
                "x": en["r"].centerx, "y": en["r"].centery - 6,
                "vx": dx_ / dist * ARROW_SPEED,
                "vy": dy_ / dist * ARROW_SPEED,
                "gravity": 0.03,
            })
            play("arrow")
            en["state"] = "recover"
            en["state_t"] = 0
            en["anim_state"].set("fire")
            en["fire_cd"] = 95
    elif en["state"] == "recover":
        en["state_t"] += 1
        if en["state_t"] > 24:
            en["state"] = "patrol"
            en["state_t"] = 0

    if g["inv"] == 0 and aabb(en["r"], p) and g["state"] != "rolling":
        if not resolve_parry(g, en):
            damage_player(g)


def update_bone_mage(g, en, p, stealth):
    """Bone mage: fires bone shards, reforms."""
    en["anim"] += 1
    en["r"].x += int(en["d"] * 0.8 * (0.3 if stealth else 1))
    if en["r"].x > en["hi"]: en["d"] = -1
    if en["r"].x < en["lo"]: en["d"] =  1

    if en["state"] == "patrol":
        en["anim_state"].set("walk")
        if en["fire_cd"] > 0:
            en["fire_cd"] -= 1
        if detect(p, en, stealth) and en["fire_cd"] <= 0:
            en["state"] = "charge"
            en["state_t"] = 0
            en["anim_state"].set("charge")
    elif en["state"] == "charge":
        en["state_t"] += 1
        if en["state_t"] >= BONE_MAGE_CHARGE:
            dx_ = p.centerx - en["r"].centerx
            dy_ = p.centery - en["r"].centery
            dist = math.hypot(dx_, dy_) or 1
            # Fire 3 shards in spread
            for i in range(-1, 2):
                angle = math.atan2(dy_, dx_) + i * 0.25
                g["fireballs"].append({
                    "x": en["r"].centerx, "y": en["r"].centery,
                    "vx": math.cos(angle) * FIREBALL_SPEED * 1.2,
                    "vy": math.sin(angle) * FIREBALL_SPEED * 1.2,
                    "kind": "bone_shard",
                })
            play("fire")
            en["state"] = "recover"
            en["state_t"] = 0
            en["anim_state"].set("fire")
            en["fire_cd"] = 90
    elif en["state"] == "recover":
        en["state_t"] += 1
        if en["state_t"] > 30:
            en["state"] = "patrol"
            en["state_t"] = 0

    if g["inv"] == 0 and aabb(en["r"], p) and g["state"] != "rolling":
        if not resolve_parry(g, en):
            damage_player(g)


def update_bone_brute(g, en, p, stealth):
    """Bone brute: massive, reforms unless shattered."""
    en["anim"] += 1
    if en["state"] in ("patrol", "approach"):
        en["r"].x += int(en["d"] * (0.9 if en["state"] == "patrol" else 1.25) * (0.5 if stealth else 1))
        if en["r"].x > en["hi"]: en["d"] = -1
        if en["r"].x < en["lo"]: en["d"] =  1

    if en["state"] == "patrol":
        en["anim_state"].set("walk")
        if detect(p, en, stealth):
            en["state"] = "approach"
            en["state_t"] = 0
    elif en["state"] == "approach":
        en["d"] = 1 if p.centerx > en["r"].centerx else -1
        en["anim_state"].set("walk")
        if abs(p.centerx - en["r"].centerx) < 85:
            en["state"] = "telegraph"
            en["state_t"] = 0
            en["anim_state"].set("telegraph")
    elif en["state"] == "telegraph":
        en["state_t"] += 1
        if en["state_t"] > BONE_BRUTE_TELEGRAPH:
            en["state"] = "attack"
            en["state_t"] = 0
            en["anim_state"].set("attack")
            reach = 62
            atk = pygame.Rect(
                en["r"].right if en["d"] > 0 else en["r"].left - reach,
                en["r"].y + 4, reach, en["r"].h - 8,
            )
            if aabb(atk, p) and g["inv"] == 0:
                if not resolve_parry(g, en):
                    damage_player(g)
    elif en["state"] == "attack":
        en["state_t"] += 1
        if en["state_t"] > 12:
            en["state"] = "recover"
            en["state_t"] = 0
    elif en["state"] == "recover":
        en["state_t"] += 1
        if en["state_t"] > 36:
            en["state"] = "patrol"
            en["state_t"] = 0

    if g["inv"] == 0 and aabb(en["r"], p) and g["state"] != "rolling":
        if not resolve_parry(g, en):
            damage_player(g)


# =============================================================================
# VOID BETWEEN ENEMIES
# =============================================================================

def update_void_walker(g, en, p, stealth):
    """Void Walker: teleports, blinks in/out of reality."""
    en["anim"] += 1

    if en["teleport_cd"] > 0:
        en["teleport_cd"] -= 1

    if en["blink_timer"] > 0:
        en["blink_timer"] -= 1
    else:
        # Random blink
        if random.random() < 0.01:
            en["blink_timer"] = random.randint(30, 90)

    if en["state"] in ("patrol", "approach"):
        en["r"].x += int(en["d"] * (1.5 if en["state"] == "patrol" else 2.0) * (0.5 if stealth else 1))
        if en["r"].x > en["hi"]: en["d"] = -1
        if en["r"].x < en["lo"]: en["d"] =  1

    if en["state"] == "patrol":
        en["anim_state"].set("walk" if en["blink_timer"] == 0 else "blink")
        if detect(p, en, stealth) and not (g.get("stealth_level") and stealth):
            en["state"] = "approach"
            en["state_t"] = 0
    elif en["state"] == "approach":
        en["d"] = 1 if p.centerx > en["r"].centerx else -1
        en["anim_state"].set("walk" if en["blink_timer"] == 0 else "blink")
        # Teleport behind player occasionally
        if en["teleport_cd"] <= 0 and abs(p.centerx - en["r"].centerx) < 180 and random.random() < 0.02:
            en["state"] = "teleport"
            en["state_t"] = 0
            en["anim_state"].set("teleport")
        elif abs(p.centerx - en["r"].centerx) < 70:
            en["state"] = "telegraph"
            en["state_t"] = 0
            en["anim_state"].set("telegraph")
    elif en["state"] == "telegraph":
        en["state_t"] += 1
        if en["state_t"] > GUARD_TELEGRAPH:
            en["state"] = "attack"
            en["state_t"] = 0
            en["anim_state"].set("attack")
            reach = 55
            atk = pygame.Rect(
                en["r"].right if en["d"] > 0 else en["r"].left - reach,
                en["r"].y + 4, reach, en["r"].h - 8,
            )
            if aabb(atk, p) and g["inv"] == 0:
                if not resolve_parry(g, en):
                    damage_player(g)
    elif en["state"] == "attack":
        en["state_t"] += 1
        if en["state_t"] > 10:
            en["state"] = "recover"
            en["state_t"] = 0
    elif en["state"] == "recover":
        en["state_t"] += 1
        if en["state_t"] > 30:
            en["state"] = "patrol"
            en["state_t"] = 0
    elif en["state"] == "teleport":
        en["state_t"] += 1
        if en["state_t"] == 10:
            # Teleport behind player
            target_x = p.centerx + (100 if en["d"] < 0 else -100)
            target_x = max(en["lo"], min(en["hi"], target_x))
            en["r"].x = target_x - en["r"].w // 2
            en["teleport_cd"] = VOID_WALKER_TELEPORT_CD
        if en["state_t"] > 20:
            en["state"] = "patrol"
            en["state_t"] = 0

    # Can't be hit while blinking
    if g["inv"] == 0 and aabb(en["r"], p) and g["state"] != "rolling":
        if en["blink_timer"] > 0:
            damage_player(g)
        elif not resolve_parry(g, en):
            damage_player(g)


def update_void_mage(g, en, p, stealth):
    """Void Mage: reality warping attacks, shifts damage types."""
    en["anim"] += 1
    en["r"].x += int(en["d"] * 0.7 * (0.3 if stealth else 1))
    if en["r"].x > en["hi"]: en["d"] = -1
    if en["r"].x < en["lo"]: en["d"] =  1

    if en["reality_shift_timer"] > 0:
        en["reality_shift_timer"] -= 1
    else:
        # Random reality shift
        if random.random() < 0.005:
            en["reality_shift_timer"] = random.randint(180, 300)

    if en["state"] == "patrol":
        en["anim_state"].set("walk" if en["reality_shift_timer"] == 0 else "shift")
        if en["fire_cd"] > 0:
            en["fire_cd"] -= 1
        if detect(p, en, stealth) and en["fire_cd"] <= 0:
            en["state"] = "charge"
            en["state_t"] = 0
            en["anim_state"].set("charge")
    elif en["state"] == "charge":
        en["state_t"] += 1
        if en["state_t"] >= VOID_MAGE_CHARGE:
            dx_ = p.centerx - en["r"].centerx
            dy_ = p.centery - en["r"].centery
            dist = math.hypot(dx_, dy_) or 1
            # Fire void projectiles that curve
            for i in range(3):
                angle = math.atan2(dy_, dx_) + (i - 1) * 0.3
                g["fireballs"].append({
                    "x": en["r"].centerx, "y": en["r"].centery,
                    "vx": math.cos(angle) * FIREBALL_SPEED,
                    "vy": math.sin(angle) * FIREBALL_SPEED,
                    "kind": "void_bolt",
                    "curve": (i - 1) * 0.05,
                })
            play("fire")
            en["state"] = "recover"
            en["state_t"] = 0
            en["anim_state"].set("fire")
            en["fire_cd"] = 80
    elif en["state"] == "recover":
        en["state_t"] += 1
        if en["state_t"] > 30:
            en["state"] = "patrol"
            en["state_t"] = 0

    if g["inv"] == 0 and aabb(en["r"], p) and g["state"] != "rolling":
        if not resolve_parry(g, en):
            damage_player(g)


def update_void_brute(g, en, p, stealth):
    """Void Brute: reality-warping heavy hitter, void charge attack."""
    en["anim"] += 1
    if en["void_charge"] > 0:
        en["void_charge"] -= 1

    if en["state"] in ("patrol", "approach"):
        en["r"].x += int(en["d"] * (0.8 if en["state"] == "patrol" else 1.3) * (0.5 if stealth else 1))
        if en["r"].x > en["hi"]: en["d"] = -1
        if en["r"].x < en["lo"]: en["d"] =  1

    if en["state"] == "patrol":
        en["anim_state"].set("walk")
        if detect(p, en, stealth):
            en["state"] = "approach"
            en["state_t"] = 0
    elif en["state"] == "approach":
        en["d"] = 1 if p.centerx > en["r"].centerx else -1
        en["anim_state"].set("walk")
        if abs(p.centerx - en["r"].centerx) < 100:
            en["state"] = "telegraph"
            en["state_t"] = 0
            en["anim_state"].set("telegraph")
            # Start void charge
            en["void_charge"] = 60
    elif en["state"] == "telegraph":
        en["state_t"] += 1
        if en["state_t"] > VOID_BRUTE_TELEGRAPH:
            en["state"] = "attack"
            en["state_t"] = 0
            en["anim_state"].set("attack")
            reach = 70
            # Void charge: longer reach, ignores parry unless perfect
            atk = pygame.Rect(
                en["r"].right if en["d"] > 0 else en["r"].left - reach,
                en["r"].y + 4, reach, en["r"].h - 8,
            )
            if aabb(atk, p) and g["inv"] == 0:
                # Void attacks are harder to parry
                if g["parry_active"] and g["parry_active"] > PARRY_STARTUP + 2:
                    resolve_parry(g, en)
                else:
                    damage_player(g)
    elif en["state"] == "attack":
        en["state_t"] += 1
        if en["state_t"] > 16:
            en["state"] = "recover"
            en["state_t"] = 0
    elif en["state"] == "recover":
        en["state_t"] += 1
        if en["state_t"] > 45:
            en["state"] = "patrol"
            en["state_t"] = 0

    if g["inv"] == 0 and aabb(en["r"], p) and g["state"] != "rolling":
        if not resolve_parry(g, en):
            damage_player(g)


def update_fireballs(g, p):
    # Update continuous apples thrown with K
    for sh in g.get("shots", [])[:]:
        if not isinstance(sh, (list, tuple)) or len(sh) < 4:
            if sh in g.get("shots", []):
                g["shots"].remove(sh)
            continue
        sh[0] += sh[2]
        sh[1] += sh[3]
        sh[3] += 0.12
        sr = pygame.Rect(int(sh[0]) - 8, int(sh[1]) - 8, 16, 16)
        hit_any = False
        for en in g["enemies"][:]:
            if aabb(sr, en["r"]):
                damage_enemy(g, en, 1)
                spawn_effect(g, "hit", int(sh[0]), int(sh[1]), life=16)
                hit_any = True
                break
        if not hit_any and g.get("boss") and g["boss"]["hp"] > 0 and aabb(sr, g["boss"]["r"]):
            damage_boss(g, 1)
            spawn_effect(g, "hit", int(sh[0]), int(sh[1]), life=16)
            hit_any = True
        if hit_any or sh[1] > GROUND + 120 or sh[0] < -200 or sh[0] > g.get("world", 50000) + 200:
            if sh in g["shots"]:
                g["shots"].remove(sh)

    for fb in g["fireballs"][:]:
        # Handle curving projectiles (void bolts)
        if fb.get("curve", 0) != 0:
            fb["vx"] += fb["curve"] * fb["vy"] * 0.1
            fb["vy"] -= fb["curve"] * fb["vx"] * 0.1

        fb["x"] += fb["vx"]
        fb["y"] += fb["vy"]
        fb["vy"] += fb.get("gravity", 0.15)
        r = pygame.Rect(int(fb["x"]) - 6, int(fb["y"]) - 6, 12, 12)

        if fb.get("reflected", False):
            hit_target = False
            for en in g["enemies"][:]:
                if aabb(r, en["r"]):
                    damage_enemy(g, en, 2)
                    spawn_effect(g, "hit", int(fb["x"]), int(fb["y"]), life=20)
                    hit_target = True
                    break
            if not hit_target and g.get("boss") and g["boss"]["hp"] > 0 and aabb(r, g["boss"]["r"]):
                damage_boss(g, 2)
                spawn_effect(g, "hit", int(fb["x"]), int(fb["y"]), life=20)
                hit_target = True
            if hit_target:
                if fb in g["fireballs"]:
                    g["fireballs"].remove(fb)
                continue
        else:
            if g["parry_active"] and aabb(r, pygame.Rect(p.centerx - 30, p.y, 60, p.height)):
                resolve_parry(g, projectile=fb)
                spawn_effect(g, "hit", int(fb["x"]), int(fb["y"]), life=20)
                continue
            if aabb(r, p) and g["inv"] == 0 and g["state"] != "rolling":
                damage_player(g)
                if fb in g["fireballs"]:
                    g["fireballs"].remove(fb)
                continue
        if fb["y"] > GROUND + 100 or fb["x"] < -100 or fb["x"] > g["world"] + 100 or fb["y"] < -100:
            if fb in g["fireballs"]:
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

    # Phase transitions
    name = b.get("name", "")
    max_hp = b["max_hp"]
    hp = b["hp"]
    phases = b.get("phases", 1)

    # Generic phase transition
    if b["phase"] < phases:
        phase_threshold = max_hp * (phases - b["phase"]) / phases
        if hp <= phase_threshold:
            b["phase"] += 1
            g["shake"] = 20
            play("boss")
            if name == "Shadow Archbishop":
                spawn_effect(g, "label", b["r"].centerx, b["r"].y - 30, life=80, text=f"PHASE {b['phase']}: DARKNESS RISES!")
            elif name == "Bone Colossus":
                spawn_effect(g, "label", b["r"].centerx, b["r"].y - 30, life=80, text=f"PHASE {b['phase']}: TRUE FORM REVEALED!")
            elif name == "Void Sovereign":
                spawn_effect(g, "label", b["r"].centerx, b["r"].y - 30, life=80, text=f"PHASE {b['phase']}: REALITY FRACTURES!")
            elif b.get("phases", 1) >= 2:
                g["lava_floor_active"] = True
                spawn_effect(g, "label", b["r"].centerx, b["r"].y - 24, life=70, text="PHASE 2: LAVA FLOOR!")

    # Dispatch to specific boss AI
    if name == "Shadow Archbishop":
        update_shadow_archbishop(g, b, p)
    elif name == "Bone Colossus":
        update_bone_colossus(g, b, p)
    elif name == "Void Sovereign":
        update_void_sovereign(g, b, p)
    else:
        # Original boss AI (Captain of the Guard, Grand Vizier)
        update_original_boss(g, b, p)


def update_original_boss(g, b, p):
    """Original boss AI for Captain of the Guard and Grand Vizier."""
    two_phase = b.get("phases", 1) >= 2
    if b["state"] == "stagger":
        b["anim"].set("stagger")
        if b["timer"] <= 0:
            b["state"] = "idle"
            b["timer"] = 25
        return

    if b["state"] == "idle":
        b["anim"].set("idle")
        b["facing"] = 1 if p.centerx > b["r"].centerx else -1
        if two_phase and b["phase"] == 1:
            dist = p.centerx - b["r"].centerx
            if abs(dist) > 88:
                b["r"].x += int((1 if dist > 0 else -1) * 2.4)
            elif b["timer"] <= 0:
                b["state"] = "telegraph"
                b["timer"] = 28
                b["anim"].set("telegraph")
            if b["timer"] <= 0 and abs(dist) > 220:
                b["state"] = "charge"
                b["timer"] = 36
                b["anim"].set("charge")
        elif b["timer"] <= 0:
            b["state"] = "charge"
            b["timer"] = 50
            b["anim"].set("charge")
    elif b["state"] == "telegraph":
        b["facing"] = 1 if p.centerx > b["r"].centerx else -1
        b["anim"].set("telegraph")
        if b["timer"] <= 0:
            b["state"] = "melee"
            b["timer"] = 14
            b["anim"].set("attack")
            reach = 70
            atk = pygame.Rect(
                b["r"].right if b["facing"] > 0 else b["r"].left - reach,
                b["r"].y + 10, reach, b["r"].h - 16,
            )
            if aabb(atk, p) and g["inv"] == 0:
                if not resolve_parry(g, boss_hit=True):
                    damage_player(g)
    elif b["state"] == "melee":
        if b["timer"] <= 0:
            b["state"] = "recover"
            b["timer"] = 36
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
            if b["phase"] == 2 and random.random() < 0.55:
                b["state"] = "teleport"
                b["teleport_t"] = 0
                b["teleport_target"] = random.randint(
                    max(300, int(p.x) - 300),
                    min(g["world"] - 200, int(p.x) + 300))
                b["anim"].set("teleport")
            else:
                b["state"] = "idle"
                b["timer"] = 32 if (two_phase and b["phase"] == 1) else (40 if b["phase"] == 1 else 25)
    elif b["state"] == "teleport":
        b["teleport_t"] += 1
        if b["teleport_t"] > 30:
            b["r"].x = b["teleport_target"] - b["r"].w // 2
            b["teleport_target"] = None
            b["state"] = "idle"
            b["timer"] = 20

    if b["hp"] > 0 and b["state"] != "stagger" and aabb(b["r"], p) and g["inv"] == 0:
        if not resolve_parry(g, boss_hit=two_phase):
            damage_player(g)


# =============================================================================
# SHADOW ARCHBISHOP (3-phase)
# =============================================================================

def update_shadow_archbishop(g, b, p):
    """Shadow Archbishop: Phase 1 - Melee/Shadow bolts, Phase 2 - Summon wraiths, Phase 3 - Reality warp."""
    if b["state"] == "stagger":
        b["anim"].set("stagger")
        if b["timer"] <= 0:
            b["state"] = "idle"
            b["timer"] = 25
        return

    if b["state"] == "idle":
        b["anim"].set("idle")
        b["facing"] = 1 if p.centerx > b["r"].centerx else -1

        if b["phase"] == 1:
            # Phase 1: Melee pressure + shadow bolts
            dist = p.centerx - b["r"].centerx
            if abs(dist) > 100:
                b["r"].x += int((1 if dist > 0 else -1) * 2.8)
            elif b["timer"] <= 0:
                if random.random() < 0.5:
                    b["state"] = "telegraph"
                    b["timer"] = 25
                    b["anim"].set("telegraph")
                else:
                    b["state"] = "shadow_bolt"
                    b["timer"] = 30
                    b["anim"].set("charge")
            if b["timer"] <= 0 and abs(dist) > 250:
                b["state"] = "charge"
                b["timer"] = 40
                b["anim"].set("charge")
            # Reset timer if it went negative (first frame)
            elif b["timer"] < 0:
                b["timer"] = random.randint(30, 60)

        elif b["phase"] == 2:
            # Phase 2: Summon wraiths, teleport, shadow bolts
            dist = p.centerx - b["r"].centerx
            if abs(dist) > 120:
                b["r"].x += int((1 if dist > 0 else -1) * 3.2)
            elif b["timer"] <= 0:
                roll = random.random()
                if roll < 0.3:
                    b["state"] = "summon_wraiths"
                    b["timer"] = 60
                    b["anim"].set("charge")
                elif roll < 0.6:
                    b["state"] = "shadow_bolt"
                    b["timer"] = 30
                    b["anim"].set("charge")
                else:
                    b["state"] = "teleport"
                    b["teleport_t"] = 0
                    b["teleport_target"] = random.randint(
                        max(300, int(p.x) - 300),
                        min(g["world"] - 200, int(p.x) + 300))
                    b["anim"].set("teleport")
            # Reset timer if it went negative (first frame)
            elif b["timer"] < 0:
                b["timer"] = random.randint(40, 80)

        elif b["phase"] == 3:
            # Phase 3: Reality warp - dark zones, rapid attacks
            if b["timer"] <= 0:
                roll = random.random()
                if roll < 0.25:
                    b["state"] = "dark_zone"
                    b["timer"] = 80
                    b["anim"].set("charge")
                elif roll < 0.5:
                    b["state"] = "shadow_bolt"
                    b["timer"] = 20
                    b["anim"].set("charge")
                elif roll < 0.75:
                    b["state"] = "teleport"
                    b["teleport_t"] = 0
                    b["teleport_target"] = random.randint(
                        max(300, int(p.x) - 400),
                        min(g["world"] - 200, int(p.x) + 400))
                    b["anim"].set("teleport")
                else:
                    b["state"] = "telegraph"
                    b["timer"] = 20
            # Reset timer if it went negative (first frame)
            elif b["timer"] < 0:
                b["timer"] = random.randint(30, 60)

    elif b["state"] == "telegraph":
        b["facing"] = 1 if p.centerx > b["r"].centerx else -1
        b["anim"].set("telegraph")
        if b["timer"] <= 0:
            b["state"] = "melee"
            b["timer"] = 16
            b["anim"].set("attack")
            reach = 80
            atk = pygame.Rect(
                b["r"].right if b["facing"] > 0 else b["r"].left - reach,
                b["r"].y + 10, reach, b["r"].h - 16,
            )
            if aabb(atk, p) and g["inv"] == 0:
                if not resolve_parry(g, boss_hit=True):
                    damage_player(g)

    elif b["state"] == "melee":
        if b["timer"] <= 0:
            b["state"] = "recover"
            b["timer"] = 40

    elif b["state"] == "charge":
        if b["timer"] <= 0:
            n = 2 if b["phase"] == 1 else (3 if b["phase"] == 2 else 4)
            for i in range(n):
                dx_ = p.centerx - b["r"].centerx + (i - n // 2) * 50
                dy_ = p.centery - b["r"].centery
                dist = math.hypot(dx_, dy_) or 1
                g["fireballs"].append({
                    "x": b["r"].centerx, "y": b["r"].centery,
                    "vx": dx_ / dist * BOSS_FIREBALL_SPEED * 1.2,
                    "vy": dy_ / dist * BOSS_FIREBALL_SPEED * 1.2,
                    "kind": "shadow_bolt",
                })
            play("fire")
            b["state"] = "recover"
            b["timer"] = 50 if b["phase"] == 1 else (40 if b["phase"] == 2 else 30)
            b["anim"].set("fire")

    elif b["state"] == "shadow_bolt":
        if b["timer"] <= 0:
            # Fire spread of shadow bolts
            for i in range(-1, 2):
                dx_ = p.centerx - b["r"].centerx + i * 80
                dy_ = p.centery - b["r"].centery
                dist = math.hypot(dx_, dy_) or 1
                g["fireballs"].append({
                    "x": b["r"].centerx, "y": b["r"].centery - 20,
                    "vx": dx_ / dist * BOSS_FIREBALL_SPEED,
                    "vy": dy_ / dist * BOSS_FIREBALL_SPEED,
                    "kind": "shadow_bolt",
                })
            play("fire")
            b["state"] = "recover"
            b["timer"] = 45
            b["anim"].set("fire")

    elif b["state"] == "summon_wraiths":
        if b["timer"] == 60:
            # Spawn 3 wraiths
            for i in range(3):
                spawn_x = b["r"].centerx + (i - 1) * 120
                g["enemies"].append(make_enemy({
                    "type": "wraith",
                    "x": max(200, min(g["world"] - 200, spawn_x)),
                    "y": GROUND - 180,
                    "lo": max(100, spawn_x - 200),
                    "hi": min(g["world"] - 100, spawn_x + 200),
                }))
            spawn_effect(g, "label", b["r"].centerx, b["r"].y - 40, life=60, text="ARISE, MY CHILDREN!")
            play("boss")
        if b["timer"] <= 0:
            b["state"] = "recover"
            b["timer"] = 50

    elif b["state"] == "dark_zone":
        if b["timer"] == 80:
            # Create dark zones that damage player
            for i in range(4):
                g["effects"].append({
                    "kind": "dark_zone",
                    "x": b["r"].centerx + (i - 1.5) * 150,
                    "y": GROUND - 50,
                    "t": 0, "life": 180,
                    "radius": 80,
                })
            spawn_effect(g, "label", b["r"].centerx, b["r"].y - 40, life=60, text="EMBRACE THE DARKNESS!")
            play("boss")
        if b["timer"] <= 0:
            b["state"] = "recover"
            b["timer"] = 40

    elif b["state"] == "teleport":
        b["teleport_t"] += 1
        if b["teleport_t"] > 25:
            b["r"].x = b["teleport_target"] - b["r"].w // 2
            b["teleport_target"] = None
            b["state"] = "idle"
            b["timer"] = 15

    elif b["state"] == "recover":
        if b["timer"] <= 0:
            b["state"] = "idle"
            b["timer"] = 30

    # Contact damage
    if b["hp"] > 0 and b["state"] not in ("stagger", "teleport") and aabb(b["r"], p) and g["inv"] == 0:
        if not resolve_parry(g, boss_hit=True):
            damage_player(g)


# =============================================================================
# BONE COLOSSUS (2-phase, screen-filling)
# =============================================================================

def update_bone_colossus(g, b, p):
    """Bone Colossus: Phase 1 - Melee/Bone shards, Phase 2 - Screen-filling, marrow pools, skull rain."""
    # Bone Colossus is larger
    if b.get("size_set", False) is False:
        b["r"].w = 140
        b["r"].h = 200
        b["size_set"] = True
        b["r"].y = GROUND - b["r"].h

    if b["state"] == "stagger":
        b["anim"].set("stagger")
        if b["timer"] <= 0:
            b["state"] = "idle"
            b["timer"] = 30
        return

    if b["state"] == "idle":
        b["anim"].set("idle")
        b["facing"] = 1 if p.centerx > b["r"].centerx else -1

        if b["phase"] == 1:
            # Phase 1: Slow melee, bone shards
            dist = p.centerx - b["r"].centerx
            if abs(dist) > 150:
                b["r"].x += int((1 if dist > 0 else -1) * 1.8)
            elif b["timer"] <= 0:
                if random.random() < 0.6:
                    b["state"] = "telegraph"
                    b["timer"] = 35
                    b["anim"].set("telegraph")
                else:
                    b["state"] = "bone_shards"
                    b["timer"] = 40
                    b["anim"].set("charge")
            # Reset timer if it went negative (first frame)
            elif b["timer"] < 0:
                b["timer"] = random.randint(40, 80)

        elif b["phase"] == 2:
            # Phase 2: Faster, marrow pools, skull rain, ground slam
            if b["timer"] <= 0:
                roll = random.random()
                if roll < 0.25:
                    b["state"] = "telegraph"
                    b["timer"] = 25
                    b["anim"].set("telegraph")
                elif roll < 0.45:
                    b["state"] = "bone_shards"
                    b["timer"] = 35
                    b["anim"].set("charge")
                elif roll < 0.65:
                    b["state"] = "marrow_pool"
                    b["timer"] = 50
                    b["anim"].set("charge")
                elif roll < 0.8:
                    b["state"] = "skull_rain"
                    b["timer"] = 60
                    b["anim"].set("charge")
                else:
                    b["state"] = "ground_slam"
                    b["timer"] = 70
                    b["anim"].set("telegraph")
            # Reset timer if it went negative (first frame)
            elif b["timer"] < 0:
                b["timer"] = random.randint(30, 60)

    elif b["state"] == "telegraph":
        b["facing"] = 1 if p.centerx > b["r"].centerx else -1
        b["anim"].set("telegraph")
        if b["timer"] <= 0:
            b["state"] = "melee"
            b["timer"] = 20
            b["anim"].set("attack")
            reach = 100
            atk = pygame.Rect(
                b["r"].right if b["facing"] > 0 else b["r"].left - reach,
                b["r"].y + 20, reach, b["r"].h - 30,
            )
            if aabb(atk, p) and g["inv"] == 0:
                if not resolve_parry(g, boss_hit=True):
                    damage_player(g)

    elif b["state"] == "melee":
        if b["timer"] <= 0:
            b["state"] = "recover"
            b["timer"] = 50

    elif b["state"] == "bone_shards":
        if b["timer"] == 40 or (b["phase"] == 2 and b["timer"] == 35):
            # Fire bone shards in spread
            count = 5 if b["phase"] == 1 else 7
            for i in range(count):
                angle = -math.pi/2 + (i / (count - 1)) * math.pi
                g["fireballs"].append({
                    "x": b["r"].centerx, "y": b["r"].centery,
                    "vx": math.cos(angle) * BOSS_FIREBALL_SPEED * 0.8,
                    "vy": math.sin(angle) * BOSS_FIREBALL_SPEED * 0.8,
                    "kind": "bone_shard",
                    "gravity": 0.2,
                })
            play("fire")
        if b["timer"] <= 0:
            b["state"] = "recover"
            b["timer"] = 45

    elif b["state"] == "marrow_pool":
        if b["timer"] == 50:
            # Create marrow pool under player
            g["effects"].append({
                "kind": "marrow_pool",
                "x": p.centerx - 100,
                "y": GROUND - 18,
                "t": 0, "life": 300,
                "w": 200, "h": 18,
            })
            spawn_effect(g, "label", b["r"].centerx, b["r"].y - 40, life=60, text="MARROW RISES!")
            play("crumble")
        if b["timer"] <= 0:
            b["state"] = "recover"
            b["timer"] = 50

    elif b["state"] == "skull_rain":
        if b["timer"] > 0 and b["timer"] % 10 == 0:
            # Rain skulls from above
            for i in range(3):
                g["fireballs"].append({
                    "kind": "falling_skull",
                    "x": p.centerx + random.randint(-200, 200),
                    "y": -50,
                    "vx": random.uniform(-1, 1),
                    "vy": random.uniform(4, 8),
                    "gravity": 0.3,
                })
            play("arrow")
        if b["timer"] <= 0:
            b["state"] = "recover"
            b["timer"] = 60

    elif b["state"] == "ground_slam":
        b["anim"].set("telegraph")
        if b["timer"] == 20:
            # Slam effect
            g["shake"] = 30
            spawn_effect(g, "label", b["r"].centerx, b["r"].y - 40, life=50, text="GROUND SLAM!")
            play("boss")
            # Shockwave
            for direction in (-1, 1):
                g["fireballs"].append({
                    "kind": "shockwave",
                    "x": b["r"].centerx,
                    "y": GROUND - 30,
                    "vx": direction * 8,
                    "vy": -5,
                    "gravity": 0.5,
                })
        if b["timer"] <= 0:
            b["state"] = "recover"
            b["timer"] = 70

    elif b["state"] == "recover":
        if b["timer"] <= 0:
            b["state"] = "idle"
            b["timer"] = 40

    # Contact damage
    if b["hp"] > 0 and b["state"] not in ("stagger",) and aabb(b["r"], p) and g["inv"] == 0:
        if not resolve_parry(g, boss_hit=True):
            damage_player(g)


# =============================================================================
# VOID SOVEREIGN (3-phase, reality-warping)
# =============================================================================

def update_void_sovereign(g, b, p):
    """Void Sovereign: Phase 1 - Void bolts/teleport, Phase 2 - Reality rifts, Phase 3 - Unmaking."""
    if b.get("size_set", False) is False:
        b["r"].w = 120
        b["r"].h = 220
        b["size_set"] = True
        b["r"].y = GROUND - b["r"].h

    if b["state"] == "stagger":
        b["anim"].set("stagger")
        if b["timer"] <= 0:
            b["state"] = "idle"
            b["timer"] = 20
        return

    if b["state"] == "idle":
        b["anim"].set("idle")
        b["facing"] = 1 if p.centerx > b["r"].centerx else -1

        if b["phase"] == 1:
            # Phase 1: Void bolts, blink, teleport
            if b["timer"] <= 0:
                roll = random.random()
                if roll < 0.4:
                    b["state"] = "void_bolt"
                    b["timer"] = 30
                    b["anim"].set("charge")
                elif roll < 0.7:
                    b["state"] = "teleport"
                    b["teleport_t"] = 0
                    b["teleport_target"] = random.randint(
                        max(300, int(p.x) - 400),
                        min(g["world"] - 200, int(p.x) + 400))
                    b["anim"].set("teleport")
                else:
                    b["state"] = "telegraph"
                    b["timer"] = 22
                    b["anim"].set("telegraph")
            # Reset timer if it went negative (first frame)
            elif b["timer"] < 0:
                b["timer"] = random.randint(30, 60)

        elif b["phase"] == 2:
            # Phase 2: Reality rifts, void walkers, phase platforms
            if b["timer"] <= 0:
                roll = random.random()
                if roll < 0.25:
                    b["state"] = "reality_rift"
                    b["timer"] = 80
                    b["anim"].set("charge")
                elif roll < 0.5:
                    b["state"] = "summon_void_walkers"
                    b["timer"] = 60
                    b["anim"].set("charge")
                elif roll < 0.7:
                    b["state"] = "void_bolt"
                    b["timer"] = 25
                    b["anim"].set("charge")
                else:
                    b["state"] = "teleport"
                    b["teleport_t"] = 0
                    b["teleport_target"] = random.randint(
                        max(300, int(p.x) - 500),
                        min(g["world"] - 200, int(p.x) + 500))
                    b["anim"].set("teleport")
            # Reset timer if it went negative (first frame)
            elif b["timer"] < 0:
                b["timer"] = random.randint(30, 60)

        elif b["phase"] == 3:
            # Phase 3: Unmaking - reality collapse, void storms, instant kill zones
            if b["timer"] <= 0:
                roll = random.random()
                if roll < 0.2:
                    b["state"] = "reality_collapse"
                    b["timer"] = 120
                    b["anim"].set("charge")
                elif roll < 0.4:
                    b["state"] = "void_storm"
                    b["timer"] = 100
                    b["anim"].set("charge")
                elif roll < 0.6:
                    b["state"] = "void_bolt"
                    b["timer"] = 15
                    b["anim"].set("charge")
                elif roll < 0.8:
                    b["state"] = "teleport"
                    b["teleport_t"] = 0
                    b["teleport_target"] = random.randint(
                        max(300, int(p.x) - 600),
                        min(g["world"] - 200, int(p.x) + 600))
                    b["anim"].set("teleport")
                else:
                    b["state"] = "telegraph"
                    b["timer"] = 18
                    b["anim"].set("telegraph")

    elif b["state"] == "telegraph":
        b["facing"] = 1 if p.centerx > b["r"].centerx else -1
        b["anim"].set("telegraph")
        if b["timer"] <= 0:
            b["state"] = "melee"
            b["timer"] = 14
            b["anim"].set("attack")
            reach = 85
            atk = pygame.Rect(
                b["r"].right if b["facing"] > 0 else b["r"].left - reach,
                b["r"].y + 15, reach, b["r"].h - 25,
            )
            if aabb(atk, p) and g["inv"] == 0:
                # Void attacks harder to parry
                if g["parry_active"] and g["parry_active"] > PARRY_STARTUP + 2:
                    resolve_parry(g, boss_hit=True)
                else:
                    damage_player(g)

    elif b["state"] == "melee":
        if b["timer"] <= 0:
            b["state"] = "recover"
            b["timer"] = 35

    elif b["state"] == "void_bolt":
        if b["timer"] <= 0:
            # Fire curving void bolts
            count = 3 if b["phase"] == 1 else (4 if b["phase"] == 2 else 5)
            for i in range(count):
                dx_ = p.centerx - b["r"].centerx + (i - count // 2) * 60
                dy_ = p.centery - b["r"].centery
                dist = math.hypot(dx_, dy_) or 1
                g["fireballs"].append({
                    "x": b["r"].centerx, "y": b["r"].centery - 30,
                    "vx": dx_ / dist * BOSS_FIREBALL_SPEED * 1.3,
                    "vy": dy_ / dist * BOSS_FIREBALL_SPEED * 1.3,
                    "kind": "void_bolt",
                    "curve": (i - count // 2) * 0.08,
                })
            play("fire")
            b["state"] = "recover"
            b["timer"] = 35 if b["phase"] == 1 else (30 if b["phase"] == 2 else 20)
            b["anim"].set("fire")

    elif b["state"] == "reality_rift":
        if b["timer"] == 80:
            # Create reality rifts (damage zones)
            for i in range(5):
                g["effects"].append({
                    "kind": "rift",
                    "x": b["r"].centerx + (i - 2) * 180,
                    "y": GROUND - 200,
                    "t": 0, "life": 240,
                    "w": 60, "h": 220,
                })
            spawn_effect(g, "label", b["r"].centerx, b["r"].y - 50, life=70, text="REALITY TEARS!")
            play("boss")
        if b["timer"] <= 0:
            b["state"] = "recover"
            b["timer"] = 50

    elif b["state"] == "summon_void_walkers":
        if b["timer"] == 60:
            for i in range(4):
                spawn_x = b["r"].centerx + (i - 1.5) * 150
                g["enemies"].append(make_enemy({
                    "type": "void_walker",
                    "x": max(200, min(g["world"] - 200, spawn_x)),
                    "y": GROUND - 48,
                    "lo": max(100, spawn_x - 250),
                    "hi": min(g["world"] - 100, spawn_x + 250),
                }))
            spawn_effect(g, "label", b["r"].centerx, b["r"].y - 40, life=60, text="VOID WALKERS, ASSEMBLE!")
            play("boss")
        if b["timer"] <= 0:
            b["state"] = "recover"
            b["timer"] = 50

    elif b["state"] == "reality_collapse":
        if b["timer"] == 120:
            # Massive reality collapse - screen-wide effect
            g["shake"] = 40
            # Create multiple rifts
            for i in range(8):
                g["effects"].append({
                    "kind": "rift",
                    "x": 200 + i * 700,
                    "y": GROUND - 300,
                    "t": 0, "life": 300,
                    "w": 80, "h": 320,
                })
            spawn_effect(g, "label", b["r"].centerx, b["r"].y - 60, life=90, text="ALL RETURNS TO NOTHING!")
            play("boss")
        if b["timer"] <= 0:
            b["state"] = "recover"
            b["timer"] = 60

    elif b["state"] == "void_storm":
        if b["timer"] > 0 and b["timer"] % 8 == 0:
            # Void projectiles from all directions
            for i in range(6):
                angle = random.uniform(0, 2 * math.pi)
                speed = random.uniform(6, 12)
                g["fireballs"].append({
                    "kind": "void_bolt",
                    "x": b["r"].centerx,
                    "y": b["r"].centery,
                    "vx": math.cos(angle) * speed,
                    "vy": math.sin(angle) * speed,
                    "curve": random.uniform(-0.1, 0.1),
                })
            play("fire")
        if b["timer"] <= 0:
            b["state"] = "recover"
            b["timer"] = 50

    elif b["state"] == "teleport":
        b["teleport_t"] += 1
        if b["teleport_t"] > 20:
            b["r"].x = b["teleport_target"] - b["r"].w // 2
            b["teleport_target"] = None
            b["state"] = "idle"
            b["timer"] = 10

    elif b["state"] == "recover":
        if b["timer"] <= 0:
            b["state"] = "idle"
            b["timer"] = 25

    # Contact damage
    if b["hp"] > 0 and b["state"] not in ("stagger", "teleport") and aabb(b["r"], p) and g["inv"] == 0:
        # Void contact is harder to parry
        if g["parry_active"] and g["parry_active"] > PARRY_STARTUP + 3:
            resolve_parry(g, boss_hit=True)
        else:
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
    for cp in g.get("collapsing_platforms", ()):
        cp["state"] = "solid"
        cp["timer"] = 0
    spawn_effect(g, "damage", p.centerx, p.y - 20, life=40, dmg=1)
    play("hurt")


def update_hazards(g):
    lv = LEVELS[g["level"]]
    p = g["p"]

    if g.get("alarm_timer", 0) > 0:
        g["alarm_timer"] -= 1

    # Moving platforms (carry player if standing on top)
    for mp in g.get("moving_platforms", ()):
        r = mp["rect"]
        old_x, old_y = r.x, r.y
        old_top, old_left, old_right = r.top, r.left, r.right
        span = max(1.0, math.hypot(mp["dx"], mp["dy"]))

        # Phase platforms (void level) - fade in/out
        if mp.get("style") == "phase":
            mp["t"] += mp["speed"] * 0.02
            phase_offset = mp.get("phase_offset", 0)
            alpha = (math.sin(mp["t"] + phase_offset) + 1) / 2  # 0 to 1
            mp["visible"] = alpha > 0.3
            mp["alpha"] = alpha
            # Still move if dx/dy set
            if mp["dx"] != 0 or mp["dy"] != 0:
                frac = 0.5 * (1.0 - math.cos(mp["t"]))
                new_x = int(round(mp["start_x"] + mp["dx"] * frac))
                new_y = int(round(mp["start_y"] + mp["dy"] * frac))
                step_x = new_x - old_x
                step_y = new_y - old_y
                r.x = new_x
                r.y = new_y
                mp["vx"] = step_x
                mp["vy"] = step_y
        else:
            mp["t"] += mp["speed"] / span * 2.0
            frac = 0.5 * (1.0 - math.cos(mp["t"]))
            new_x = int(round(mp["start_x"] + mp["dx"] * frac))
            new_y = int(round(mp["start_y"] + mp["dy"] * frac))
            step_x = new_x - old_x
            step_y = new_y - old_y
            r.x = new_x
            r.y = new_y
            mp["vx"] = step_x
            mp["vy"] = step_y
            mp["visible"] = True
            mp["alpha"] = 1.0

        # Carry player if standing on top and platform is visible
        if mp.get("visible", True) and p.bottom == old_top and p.right > old_left and p.left < old_right:
            p.x = clamp(p.x + mp.get("vx", 0), 0, g["world"] - p.w)
            p.y += mp.get("vy", 0)

    # Collapsing platforms
    for cp in g.get("collapsing_platforms", ()):
        r = cp["rect"]
        if cp["state"] == "solid":
            if p.bottom == r.top and p.right > r.left and p.left < r.right:
                cp["state"] = "shaking"
                cp["timer"] = 32
                play("crumble")
        elif cp["state"] == "shaking":
            cp["timer"] -= 1
            if cp["timer"] <= 0:
                cp["state"] = "fallen"
                cp["timer"] = 150
        elif cp["state"] == "fallen":
            cp["timer"] -= 1
            if cp["timer"] <= 0:
                cp["state"] = "solid"
                cp["timer"] = 0

    # Spikes
    for sp in g.get("spikes", ()):
        if aabb(sp, p) and g["inv"] == 0:
            play("spike")
            damage_player(g)
            break

    # Marrow pools (Bone Wastes)
    for h in lv.get("hazards", []):
        if h.get("type") == "marrow":
            mr = pygame.Rect(h["x"], h["y"], h["w"], h.get("h", 18))
            if aabb(mr, p) and g["inv"] == 0:
                play("spike")
                damage_player(g)
                break

    # Void rifts (Void Between)
    for h in lv.get("hazards", []):
        if h.get("type") == "rift":
            rr = pygame.Rect(h["x"], h["y"], h["w"], h.get("h", 18))
            if aabb(rr, p) and g["inv"] == 0:
                # Rift teleports player back with damage
                play("hurt")
                damage_player(g)
                g["p"].x = max(0, g["p"].x - 200)
                g["vy"] = -10
                break

    # Boss phase 2 lava floor
    if g.get("lava_floor_active"):
        if random.random() < 0.25:
            bx = g["boss"]["home_x"] if g.get("boss") else g["world"] - 600
            g["lava_bubbles"].append({
                "x": random.randint(max(0, bx - 500), min(g["world"], bx + 500)),
                "y": GROUND + 10,
                "vy": random.uniform(-1.8, -0.9),
                "t": 0, "life": 45,
                "r": random.randint(2, 5),
            })
        if p.bottom >= GROUND - 2 and g["inv"] == 0:
            damage_player(g)
            g["vy"] = -13

    is_lava = lv.get("lava") or g.get("lava_floor_active")
    if is_lava:
        for bub in g["lava_bubbles"][:]:
            bub["y"] += bub["vy"]
            bub["t"] += 1
            if bub["t"] >= bub["life"]:
                g["lava_bubbles"].remove(bub)

        if random.random() < 0.15:
            g["lava_bubbles"].append({
                "x": random.randint(0, g["world"] + 400),
                "y": GROUND + 20,
                "vy": random.uniform(-1.5, -0.8),
                "t": 0, "life": 60,
                "r": random.randint(2, 5),
            })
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

    # Pitfalls removed in endless mode; non-endless lava/pits keep normal handling.
    if g.get("endless_mode") and g["p"].bottom > GROUND:
        g["p"].bottom = GROUND
        g["vy"] = 0
        g["on_ground"] = True
    elif is_lava and g["p"].top > GROUND + 20:
        if not g.get("fall_resolved", False):
            g["fall_resolved"] = True
            g["lives"] -= 1
            g["damage_taken"] += 1
            g["boss_flawless"] = False
            if g["lives"] > 0:
                respawn_at_checkpoint(g)
    elif g["p"].top <= GROUND:
        g["fall_resolved"] = False

    # Boss effect zones (dark zones, marrow pools, rifts from boss attacks)
    for ef in g.get("effects", [])[:]:
        ef["t"] += 1
        if ef["t"] >= ef["life"]:
            g["effects"].remove(ef)
            continue

        if ef["kind"] == "dark_zone":
            # Shadow Archbishop Phase 3: dark zones damage player
            dz = pygame.Rect(ef["x"] - ef["radius"], ef["y"] - ef["radius"],
                           ef["radius"] * 2, ef["radius"] * 2)
            if aabb(dz, p) and g["inv"] == 0:
                damage_player(g)
                g["vy"] = -8

        elif ef["kind"] == "marrow_pool":
            # Bone Colossus Phase 2: marrow pool
            mp = pygame.Rect(ef["x"], ef["y"], ef["w"], ef["h"])
            if aabb(mp, p) and g["inv"] == 0:
                play("spike")
                damage_player(g)

        elif ef["kind"] == "rift":
            # Bone Colossus/Void Sovereign: reality rifts
            rf = pygame.Rect(ef["x"], ef["y"], ef["w"], ef["h"])
            if aabb(rf, p) and g["inv"] == 0:
                damage_player(g)
                g["vy"] = -10


def update_checkpoints(g):
    for cp in g["checkpoints"]:
        if g["p"].x >= cp and cp > g["last_checkpoint"]:
            g["last_checkpoint"] = cp
            g["checkpoint_flash"] = 90
            spawn_effect(g, "checkpoint", cp, GROUND - 32, life=60)
            play("select")
