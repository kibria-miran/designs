"""
player.py — Player update logic (movement, attacks, replay integration).
"""

import pygame

from config import (
    PLAYER_SPEED, STEALTH_SPEED, GRAVITY, MAX_FALL,
    JUMP_VEL, INVULN_FRAMES, COMBO_TIMEOUT,
    SWORD_STARTUP, SWORD_ACTIVE, SWORD_RECOVERY,
    PARRY_STARTUP, PARRY_ACTIVE, PARRY_RECOVERY,
    ROLL_FRAMES, ROLL_CD, ROLL_SPEED, STEALTH_FRAMES,
    CHARGE_MAX, GROUND,
)
from entities import on_floor, iter_solid_platforms, aabb, clamp
from replay_sys import INPUT, trigger_player_action
from audio import play
from anim import spawn_effect


def update_player(g):
    p = g["p"]
    g["tick"] += 1
    if g["inv"] > 0:        g["inv"] -= 1
    if g["combo_timer"] > 0: g["combo_timer"] -= 1
    if g["roll_cd"] > 0:    g["roll_cd"] -= 1
    if g["stealth"] > 0:    g["stealth"] -= 1
    if g["parry_cd"] > 0:   g["parry_cd"] -= 1

    # ------------------------------------------------------------------
    # Replay playback
    # ------------------------------------------------------------------
    if g["replay"] and g["replay_mode"]:
        rp = g["replay"]
        while (g["replay_event_idx"] < len(rp.events) and
               rp.events[g["replay_event_idx"]][0] <= rp.frame):
            _, act = rp.events[g["replay_event_idx"]]
            trigger_player_action(g, act)
            g["replay_event_idx"] += 1
        while (g["replay_snap_idx"] < len(rp.pose_snapshots) and
               rp.pose_snapshots[g["replay_snap_idx"]][0] <= rp.frame):
            _, sx, sy, svy, sface = rp.pose_snapshots[g["replay_snap_idx"]]
            if abs(p.x - sx) > 12 or abs(p.y - sy) > 12:
                p.x  = sx
                p.y  = sy
                g["vy"]   = svy
                g["face"] = sface
            g["replay_snap_idx"] += 1
        rp.frame += 1

    # ------------------------------------------------------------------
    # Animation selection
    # ------------------------------------------------------------------
    if g["state"] == "hurt":
        g["hero_anim"].set("hurt")
    elif g["state"] == "rolling":
        g["hero_anim"].set("roll")
    elif g["state"] == "parrying":
        g["hero_anim"].set("parry")
    elif g["state"] == "charging":
        g["hero_anim"].set("charge")
    elif g["state"] == "attacking":
        g["hero_anim"].set(f"attack{max(1, min(3, g['attack_chain']))}")
    elif not on_floor(g):
        g["hero_anim"].set("jump" if g["vy"] < 0 else "fall")
    elif g["stealth"] > 0:
        g["hero_anim"].set("stealth")
    elif INPUT.left or INPUT.right:
        g["hero_anim"].set("run")
    else:
        g["hero_anim"].set("idle")
    g["hero_anim"].update()

    # ------------------------------------------------------------------
    # Horizontal movement
    # ------------------------------------------------------------------
    dx = 0
    if g["state"] not in ("attacking", "rolling", "parrying", "hurt", "charging"):
        dx = (1 if INPUT.right else 0) - (1 if INPUT.left else 0)
    if dx:
        g["face"] = dx
        if on_floor(g):
            g["anim"] += 1
    speed = STEALTH_SPEED if g["stealth"] > 0 else PLAYER_SPEED
    if g["state"] == "rolling":
        p.x += g["face"] * ROLL_SPEED
    elif g["state"] == "charging":
        p.x += dx * (speed * 0.3)
    else:
        p.x += dx * speed
    # Endless mode also allows walking back through already-generated chunks.
    left_limit = 0
    p.x = clamp(p.x, left_limit, g["world"] - p.w)

    # ------------------------------------------------------------------
    # Vertical movement / gravity
    # ------------------------------------------------------------------
    prev_bottom = p.bottom
    g["vy"] = min(g["vy"] + GRAVITY, MAX_FALL)
    p.y += int(g["vy"])
    landed = False
    if g["vy"] >= 0:
        ground_segments = g.get("ground_segments", [(0, g["world"])])
        on_ground_segment = any(p.right > left and p.left < right for left, right in ground_segments)
        if p.bottom >= GROUND and on_ground_segment:
            p.bottom = GROUND
            g["vy"] = 0
            landed = True
        else:
            for pl in iter_solid_platforms(g):
                if (prev_bottom <= pl.top <= p.bottom and
                        p.right > pl.left and p.left < pl.right):
                    p.bottom = pl.top
                    g["vy"] = 0
                    landed = True
                    break
    if landed and g["state"] not in ("rolling",):
        if g["state"] in ("jumping", "falling", "idle"):
            g["state"] = "idle"
            spawn_effect(g, "hit", p.centerx, p.bottom - 4, life=12)
            play("land")
    g["on_ground"] = landed or (g["vy"] == 0 and p.bottom == GROUND and any(p.right > left and p.left < right for left, right in g.get("ground_segments", [(0, g["world"])])))

    # ------------------------------------------------------------------
    # State timers
    # ------------------------------------------------------------------
    if g["state"] == "attacking":
        g["state_t"] += 1
        if g["state_t"] >= SWORD_STARTUP + SWORD_ACTIVE + SWORD_RECOVERY:
            g["state"] = "idle"
            g["state_t"] = 0
            g["attack_hits"].clear()
            g["charge"] = 0
    if g["state"] == "parrying":
        g["state_t"] += 1
        if g["state_t"] >= PARRY_STARTUP + PARRY_ACTIVE + PARRY_RECOVERY:
            g["state"] = "idle"
            g["state_t"] = 0
            g["parry_active"] = 0
    if g["state"] == "rolling":
        g["roll_t"] -= 1
        if g["roll_t"] <= 0:
            g["state"] = "idle"
    if g["state"] == "hurt":
        g["state_t"] += 1
        if g["state_t"] > 20:
            g["state"] = "idle"
    if g["attack_chain_t"] > 0:
        g["attack_chain_t"] -= 1
    else:
        g["attack_chain"] = 0
    if g["state"] == "charging" and g["charging"]:
        g["charge"] = min(g["charge"] + 1, CHARGE_MAX)
        g["state_t"] += 1

    # ------------------------------------------------------------------
    # Apple shots
    # ------------------------------------------------------------------
    for sh in g["shots"][:]:
        sh[0] += 12 * sh[2]
        r = pygame.Rect(sh[0] - 6, sh[1] - 6, 12, 12)
        gone = sh[0] < 0 or sh[0] > g["world"]
        for en in g["enemies"][:]:
            if r.colliderect(en["r"]):
                from combat import damage_enemy
                damage_enemy(g, en, 1)
                gone = True
                break
        if not gone and g["boss"] and g["boss"]["hp"] > 0 and r.colliderect(g["boss"]["r"]):
            from combat import damage_boss
            damage_boss(g, 1)
            gone = True
        if gone and sh in g["shots"]:
            g["shots"].remove(sh)

    # ------------------------------------------------------------------
    # Sword hitbox
    # ------------------------------------------------------------------
    if g["state"] == "attacking":
        in_active = SWORD_STARTUP <= g["state_t"] < SWORD_STARTUP + SWORD_ACTIVE
        if in_active:
            reach = 64 if g.get("attack_damage", 1) >= 3 else (56 if g.get("attack_damage", 1) == 2 else 50)
            hx = p.right if g["face"] > 0 else p.left - reach
            hitbox = pygame.Rect(hx, p.y, reach, p.height)
            for en in g["enemies"][:]:
                if id(en) in g["attack_hits"]:
                    continue
                if aabb(hitbox, en["r"]):
                    from combat import damage_enemy
                    dmg = g.get("attack_damage", 1)
                    damage_enemy(g, en, dmg)
                    g["attack_hits"].add(id(en))
            if g["boss"] and g["boss"]["hp"] > 0 and aabb(hitbox, g["boss"]["r"]):
                if ("boss",) not in g["attack_hits"]:
                    from combat import damage_boss
                    dmg = g.get("attack_damage", 1)
                    damage_boss(g, dmg)
                    g["attack_hits"].add(("boss",))

    # ------------------------------------------------------------------
    # Parry window
    # ------------------------------------------------------------------
    if g["state"] == "parrying":
        if PARRY_STARTUP <= g["state_t"] < PARRY_STARTUP + PARRY_ACTIVE:
            g["parry_active"] = 1
        else:
            g["parry_active"] = 0

    # ------------------------------------------------------------------
    # Replay recording
    # ------------------------------------------------------------------
    if g["replay"] and not g["replay_mode"]:
        for key, btn in (
            ("jump",    INPUT.jump),
            ("sword",   INPUT.sword),
            ("parry",   INPUT.parry),
            ("apple",   INPUT.apple),
            ("roll",    INPUT.roll),
            ("stealth", INPUT.stealth),
        ):
            if btn and not g["prev_buttons"].get(key, False):
                g["replay"].record_action(key)
            g["prev_buttons"][key] = btn
        g["replay"].snapshot(g)
        g["replay"].frame += 1
