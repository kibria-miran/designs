"""
drawing.py — All rendering functions for gameplay world and HUD.
"""

import math
import random
import pygame

from config import (
    screen, clock, font, small, tiny, big, huge, mono,
    W, H, GROUND, GOLD, RED, GREEN, BLUE, WHITE, DARK,
    COMBO_TIMEOUT, PARRY_STARTUP, PARRY_ACTIVE, CHARGE_MAX,
    JOYSTICKS,
)
from themes import THEMES, BGS, FARS, GLOW
from levels import LEVELS
from sprites import draw_sprite_anim, SPRITES
from entities import clamp
from audio import play
from anim import spawn_effect
from save import SAVE, TOAST


# ---------------------------------------------------------------------------
# Decoration helpers
# ---------------------------------------------------------------------------

def draw_chain(x, y0, y1, t, offset=0):
    for i in range(int(y0), int(y1), 12):
        xx = x + math.sin(t * 0.02 + i * 0.05 + offset) * 2
        pygame.draw.ellipse(screen, (30, 30, 60),   (xx - 5, i, 10, 12))
        pygame.draw.ellipse(screen, (90, 90, 130),  (xx - 5, i, 10, 12), 2)


def draw_lantern(x, y, t):
    scale = 1.0 + math.sin(t * 0.04) * 0.08
    glow = pygame.transform.smoothscale(GLOW, (int(120 * scale), int(120 * scale)))
    screen.blit(glow, (x - 60 * scale, y - 60 * scale))
    cx = x + math.sin(t * 0.03) * 4
    pygame.draw.line(screen, (60, 40, 20), (x, y - 40), (cx, y - 14), 2)
    pygame.draw.polygon(screen, (200, 130, 40),
        [(cx - 10, y - 14), (cx + 10, y - 14), (cx + 6, y + 12), (cx - 6, y + 12)])
    fl = math.sin(t * 0.2 + x) * 2
    pygame.draw.polygon(screen, (255, 240, 160),
        [(cx, y - 12 + fl), (cx - 4, y + 8 + fl), (cx + 4, y + 8 + fl)])
    pygame.draw.polygon(screen, (255, 200, 80),
        [(cx, y - 10 + fl * 0.5), (cx - 3, y + 6), (cx + 3, y + 6)])
    pygame.draw.rect(screen, (120, 70, 20), (cx - 12, y - 16, 24, 4))


def draw_gem(r, cam, t):
    cx = r.centerx - cam
    cy = r.centery + math.sin(t * 0.1 + r.x) * 3
    if not draw_sprite_anim("gem", int(t * 0.15 + r.x), cx - 16, cy - 16):
        pulse = 1 + math.sin(t * 0.15 + r.x) * 0.15
        glow = pygame.Surface((40, 40), pygame.SRCALPHA)
        for rr in range(20, 0, -2):
            a = int(30 * (1 - rr / 20) * pulse)
            pygame.draw.circle(glow, (100, 230, 255, a), (20, 20), rr)
        screen.blit(glow, (cx - 20, cy - 20))
        pts = [(cx, cy - 11), (cx + 10, cy), (cx, cy + 11), (cx - 10, cy)]
        pygame.draw.polygon(screen, (100, 230, 255), pts)
        pygame.draw.polygon(screen, (30, 130, 180), pts, 2)


def draw_apple(r, cam):
    cx, cy = r.centerx - cam, r.centery
    if not draw_sprite_anim("apple", 0, cx - 16, cy - 16):
        pygame.draw.circle(screen, (200, 40, 40), (cx, cy), 10)


def draw_heart(r, cam):
    cx, cy = r.centerx - cam, r.centery
    if not draw_sprite_anim("heart", 0, cx - 16, cy - 16):
        pygame.draw.circle(screen, (220, 40, 60), (cx - 5, cy - 3), 6)
        pygame.draw.circle(screen, (220, 40, 60), (cx + 5, cy - 3), 6)
        pygame.draw.polygon(screen, (220, 40, 60),
            [(cx - 11, cy), (cx + 11, cy), (cx, cy + 10)])


# ---------------------------------------------------------------------------
# Enemy rendering
# ---------------------------------------------------------------------------

def draw_guard(en, cam, t):
    r = en["r"]
    x, y = r.x - cam, r.y
    state = en["anim_state"].name
    frame = en["anim_state"].frame
    if draw_sprite_anim(f"guard_{state}", frame, x - 16, y - 8, flip=(en["d"] < 0)):
        if state == "telegraph":
            pygame.draw.rect(screen, (255, 60, 60), r.move(-cam, 0), 3)
        for i in range(en["max_hp"]):
            c = (240, 60, 60) if i < en["hp"] else (60, 20, 20)
            pygame.draw.rect(screen, c, (x + 6 + i * 10, y - 12, 6, 3))
        return
    walk = math.sin(t * 0.15 + en["phase"]) * 2 if state == "walk" else 0
    col  = (255, 255, 255) if en["flash"] > 0 else (90, 100, 130)
    pygame.draw.rect(screen, (40, 45, 70), (x + 6,  y + 32 + walk, 8, 16))
    pygame.draw.rect(screen, (40, 45, 70), (x + 20, y + 32 - walk, 8, 16))
    pygame.draw.rect(screen, col,          (x + 4,  y + 14, 26, 22))
    pygame.draw.circle(screen, (220, 170, 120), (x + 17, y + 10), 9)
    pygame.draw.rect(screen, (120, 130, 160), (x + 7, y, 20, 8))
    for i in range(en["max_hp"]):
        c = (240, 60, 60) if i < en["hp"] else (60, 20, 20)
        pygame.draw.rect(screen, c, (x + 6 + i * 10, y - 12, 6, 3))


def draw_bat(en, cam, t):
    r = en["r"]
    x, y = r.x - cam, r.y
    state = en["anim_state"].name
    frame = en["anim_state"].frame
    if draw_sprite_anim(f"bat_{state}", frame, x - 16, y - 8):
        return
    flap = math.sin(t * 0.3 + en["phase"]) * (8 if state != "dive" else 12)
    col  = (255, 255, 255) if en["flash"] > 0 else (60, 30, 80)
    pygame.draw.ellipse(screen, col, (x + 8, y + 4, 14, 18))
    pygame.draw.polygon(screen, (100, 60, 130),
        [(x + 12, y + 8), (x - 10, y - 4 + flap), (x - 14, y + 8), (x + 4, y + 12)])
    pygame.draw.polygon(screen, (100, 60, 130),
        [(x + 18, y + 8), (x + 40, y - 4 + flap), (x + 44, y + 8), (x + 26, y + 12)])


def draw_mage(en, cam, t):
    r = en["r"]
    x, y = r.x - cam, r.y
    state = en["anim_state"].name
    frame = en["anim_state"].frame
    if draw_sprite_anim(f"mage_{state}", frame, x - 16, y - 8):
        if state == "charge":
            gs   = 20 + int(math.sin(t * 0.3) * 4)
            glow = pygame.Surface((gs * 2, gs * 2), pygame.SRCALPHA)
            for rr in range(gs, 0, -3):
                pygame.draw.circle(glow, (255, 120, 60, 80), (gs, gs), rr)
            screen.blit(glow, (x + 36 - gs, y - 12 - gs))
        for i in range(en["max_hp"]):
            c = (240, 60, 60) if i < en["hp"] else (60, 20, 20)
            pygame.draw.rect(screen, c, (x + 6 + i * 10, y - 16, 6, 3))
        return
    col = (255, 255, 255) if en["flash"] > 0 else (60, 30, 90)
    pygame.draw.rect(screen, col, (x + 4, y + 20, 26, 30))
    pygame.draw.circle(screen, (220, 170, 120), (x + 17, y + 12), 10)
    pygame.draw.polygon(screen, (80, 40, 130),
        [(x + 2, y + 4), (x + 17, y - 20), (x + 32, y + 4)])


def draw_boss(g, cam):
    b = g["boss"]
    if not b or (b["hp"] <= 0 and b["anim"].name != "die"):
        return
    r     = b["r"].move(-cam, 0)
    state = b["anim"].name
    frame = b["anim"].frame
    if draw_sprite_anim(f"boss_{state}", frame, r.x - 16, r.y - 8, scale=1.8):
        if state == "charge":
            pygame.draw.rect(screen, (255, 80, 80), r, 3)
        if state == "teleport" and b["teleport_target"] is not None:
            tx = b["teleport_target"] - cam
            pygame.draw.circle(screen, (140, 100, 255), (int(tx), r.y + r.h // 2), 30, 2)
        if b["hp"] > 0:
            bar = pygame.Rect(r.x, r.y - 50, r.w, 8)
            pygame.draw.rect(screen, (60, 0, 0), bar)
            pygame.draw.rect(screen, (230, 50, 50),
                (bar.x, bar.y, int(bar.w * b["hp"] / b["max_hp"]), bar.h))
            pygame.draw.rect(screen, (255, 255, 255), bar, 1)
        return
    col = (255, 255, 255) if b["flash"] > 0 else (80, 20, 120)
    pygame.draw.rect(screen, col, r)
    pygame.draw.circle(screen, (220, 170, 120), (r.x + 30, r.y + 20), 14)
    pygame.draw.polygon(screen, (140, 60, 200),
        [(r.x + 4, r.y + 6), (r.x + 30, r.y - 30), (r.x + 56, r.y + 6)])


def draw_hero(g, cam):
    p, face = g["p"], g["face"]
    if g["inv"] > 0 and (g["inv"] // 5) % 2:
        return
    x, y  = p.x - cam, p.y
    state = g["hero_anim"].name
    frame = g["hero_anim"].frame
    if draw_sprite_anim(f"hero_{state}", frame, x - 16, y - 8, flip=(face < 0)):
        if state == "parry" and g["parry_active"]:
            pygame.draw.circle(screen, (200, 240, 255),
                (x + 14 + face * 20, y + 24), 14, 2)
        if state == "charge" and g["state"] == "charging" and g["charge"] > 0:
            ratio = g["charge"] / CHARGE_MAX
            pygame.draw.arc(screen, (255, 200, 60),
                (x - 8, y + 4, 44, 44), 0, math.pi * 2 * ratio, 2)
        return
    bob   = int(math.sin(g["anim"] * 0.35) * 2)  if state == "run" else 0
    swing = int(math.sin(g["anim"] * 0.35) * 7)  if state == "run" else 0
    pygame.draw.rect(screen, (235, 235, 230), (x + 3 + swing,  y + 36 + bob, 10, 16))
    pygame.draw.rect(screen, (215, 215, 210), (x + 15 - swing, y + 36 + bob, 10, 16))
    pygame.draw.rect(screen, (40, 150, 150),  (x + 4, y + 20 + bob, 22, 18))
    pygame.draw.rect(screen, (230, 200, 100), (x + 10, y + 26 + bob, 10, 6))
    for i, s in enumerate(g["scarf"]):
        if i > 0:
            pygame.draw.line(screen, (230, 140, 40),
                (s[0] - cam, s[1]),
                (g["scarf"][i - 1][0] - cam, g["scarf"][i - 1][1]),
                max(1, 5 - i))
    pygame.draw.circle(screen, (225, 170, 120), (x + 14, y + 12 + bob), 9)
    pygame.draw.rect(screen, (40, 30, 30),   (x + 5, y + 1  + bob, 18, 6))
    pygame.draw.rect(screen, (60, 190, 90),  (x + 5, y + 6  + bob, 18, 3))


# ---------------------------------------------------------------------------
# Effects, HUD, debug
# ---------------------------------------------------------------------------

def draw_effects(g, cam):
    for ef in g["effects"]:
        a = max(0.0, 1.0 - ef["t"] / ef["life"])
        x = int(ef["x"] - cam)
        y = int(ef["y"])
        if ef["kind"] == "hit":
            for i in range(6):
                ang  = i * (math.pi * 2 / 6) + ef["t"] * 0.2
                dist = ef["t"] * 3
                px   = int(x + math.cos(ang) * dist)
                py   = int(y + math.sin(ang) * dist)
                pygame.draw.circle(screen, (255, 220, 100), (px, py), max(1, int(3 * a)))
        elif ef["kind"] == "damage":
            txt = font.render(str(ef["dmg"]), True, (255, 100, 100))
            txt.set_alpha(int(255 * a))
            screen.blit(txt, (x - txt.get_width() // 2, y - int(ef["t"] * 1.2)))
        elif ef["kind"] == "combo":
            txt = font.render(f"x{ef['mult']}", True, (255, 220, 80))
            txt.set_alpha(int(255 * a))
            screen.blit(txt, (x - txt.get_width() // 2, y - int(ef["t"] * 1.5)))
        elif ef["kind"] == "pickup":
            for rv in range(3):
                rad = ef["t"] * 2 + rv * 6
                pygame.draw.circle(screen, (100, 240, 255), (x, y),
                    max(1, int(rad)), max(1, int(2 * a)))
        elif ef["kind"] == "perfect":
            txt = font.render("PERFECT!", True, (255, 240, 120))
            txt.set_alpha(int(255 * a))
            screen.blit(txt, (x - txt.get_width() // 2, y - int(ef["t"] * 1.5)))


def draw_hud(g):
    panel = pygame.Surface((360, 100), pygame.SRCALPHA)
    pygame.draw.rect(panel, (12, 10, 38, 195), (0, 0, 360, 100), border_radius=8)
    pygame.draw.rect(panel, GOLD, (0, 0, 360, 100), 2, border_radius=8)
    screen.blit(panel, (10, 10))

    for i in range(g["lives"]):
        cx = 30 + i * 26
        cy = 30
        pygame.draw.circle(screen, (228, 42, 64), (cx - 4, cy - 2), 5)
        pygame.draw.circle(screen, (228, 42, 64), (cx + 4, cy - 2), 5)
        pygame.draw.polygon(screen, (228, 42, 64), [(cx - 9, cy), (cx + 9, cy), (cx, cy + 9)])
        pygame.draw.circle(screen, (255, 140, 150), (cx - 4, cy - 3), 2)

    pygame.draw.circle(screen, (210, 38, 42), (30, 66), 9)
    pygame.draw.circle(screen, (255, 110, 105), (27, 63), 3)
    pygame.draw.line(screen, (68, 152, 44), (30, 57), (34, 52), 2)
    screen.blit(font.render(f"x{g['apples']}", True, GOLD), (44, 52))
    screen.blit(font.render(f"{g['score']:06d}", True, GOLD), (140, 52))

    if g["elapsed"] > 0:
        mins = int(g["elapsed"] // 60)
        secs = g["elapsed"] % 60
        screen.blit(small.render(f"{mins:02d}:{secs:05.2f}", True, GOLD), (270, 80))

    if g["replay_mode"]:
        rb = small.render("REPLAY PLAYBACK", True, GREEN)
        screen.blit(rb, (W // 2 - rb.get_width() // 2, 16))

    if g["combo_timer"] > 0 and g["combo"] > 0:
        cx   = W - 220
        mult = min(5, 1 + g["combo"] // 3)
        ct   = font.render(f"COMBO x{mult}  ({g['combo']})", True, (255, 180, 60))
        screen.blit(ct, (cx, 20))
        bar = pygame.Rect(cx, 56, 180, 6)
        pygame.draw.rect(screen, (60, 40, 10), bar)
        pygame.draw.rect(screen, (255, 200, 60),
            (bar.x, bar.y, int(bar.w * g["combo_timer"] / COMBO_TIMEOUT), bar.h))

    ry = H - 96
    cd_panel = pygame.Surface((160, 74), pygame.SRCALPHA)
    pygame.draw.rect(cd_panel, (12, 10, 38, 165), (0, 0, 160, 74), border_radius=6)
    pygame.draw.rect(cd_panel, (120, 100, 160, 150), (0, 0, 160, 74), 1, border_radius=6)
    screen.blit(cd_panel, (W - 230, ry - 6))
    screen.blit(small.render("I ROLL",    True, GREEN if g["roll_cd"] <= 0   else (100, 100, 100)), (W - 218, ry))
    screen.blit(small.render("S STEALTH", True, BLUE  if g["stealth"] <= 0   else (100, 100, 100)), (W - 218, ry + 22))
    screen.blit(small.render("L PARRY",   True, GOLD  if g["parry_cd"] <= 0  else (100, 100, 100)), (W - 218, ry + 44))

    hint_bg = pygame.Surface((620, 22), pygame.SRCALPHA)
    pygame.draw.rect(hint_bg, (10, 8, 28, 150), (0, 0, 620, 22), border_radius=4)
    screen.blit(hint_bg, (6, H - 25))
    hint = small.render(
        "WASD/Arrows move  J sword  L parry  K apple  I roll  S stealth  ESC pause",
        True, (200, 200, 220))
    screen.blit(hint, (12, H - 22))


def draw_debug(g):
    p   = g["p"]
    cam = clamp(p.x - W // 3, 0, g["world"] - W)
    pygame.draw.rect(screen, (0, 255, 0), (p.x - cam, p.y, p.w, p.h), 1)
    for pl in g["platforms"]:
        pygame.draw.rect(screen, (255, 255, 0), pl.move(-cam, 0), 1)
    for en in g["enemies"]:
        pygame.draw.rect(screen, (255, 0, 0), en["r"].move(-cam, 0), 1)
    if g["boss"] and g["boss"]["hp"] > 0:
        pygame.draw.rect(screen, (255, 0, 255), g["boss"]["r"].move(-cam, 0), 1)
    for fb in g["fireballs"]:
        pygame.draw.rect(screen, (255, 100, 0),
            (int(fb["x"] - cam) - 6, int(fb["y"]) - 6, 12, 12), 1)
    lines = [
        f"FPS: {clock.get_fps():.1f}",
        f"State: {g['state']}  t={g['state_t']}",
        f"Pos: ({p.x}, {p.y})  vy={g['vy']:.1f}",
        f"HP: {g['lives']}  Combo: {g['combo']}  Score: {g['score']}",
        f"Enemies: {len(g['enemies'])}  Fireballs: {len(g['fireballs'])}",
        f"Level: {g['level']+1}  World: {g['world']}",
        f"Elapsed: {g['elapsed']:.2f}s",
        f"Replay: {'PLAY' if g['replay_mode'] else ('REC' if g['replay'] else 'OFF')}",
        f"Joysticks: {len(JOYSTICKS)}",
    ]
    y0 = 120
    for i, ln in enumerate(lines):
        txt = mono.render(ln, True, (0, 255, 0))
        bg  = pygame.Surface((txt.get_width() + 8, 18), pygame.SRCALPHA)
        bg.fill((0, 0, 0, 180))
        screen.blit(bg,  (W - 460, y0 + i * 20))
        screen.blit(txt, (W - 456, y0 + i * 20))


# ---------------------------------------------------------------------------
# Main world draw
# ---------------------------------------------------------------------------

def draw_world(g):
    th  = THEMES[LEVELS[g["level"]]["theme"]]
    p   = g["p"]
    cam = clamp(p.x - W // 3, 0, g["world"] - W)
    if g["shake"] > 0:
        cam += random.randint(-4, 4)
        g["shake"] -= 1

    theme = LEVELS[g["level"]]["theme"]
    bg    = BGS[theme]
    off1  = int(cam * 0.05) % W
    screen.blit(bg, (-off1, 0))
    screen.blit(bg, (W - off1, 0))

    far  = FARS[theme]
    off2 = int(cam * 0.2) % W
    screen.blit(far, (-off2, 0))
    screen.blit(far, (W - off2, 0))

    for cx in range(-1, 9):
        bx = cx * 220 - int(cam * 0.4) % 220
        draw_chain(bx,       0,      300,    g["tick"], cx)
        draw_chain(bx + 100, 200,    GROUND, g["tick"], cx + 3)

    for cx in range(-1, 8):
        lx = cx * 300 - int(cam * 0.35) % 300 + 120
        draw_lantern(lx, 80, g["tick"])

    is_lava = LEVELS[g["level"]].get("lava", False)
    if is_lava:
        # Lava fills the pit; only explicit ground segments are solid.
        pygame.draw.rect(screen, (45, 15, 20), (0, GROUND, W, H - GROUND))
        for x in range(0, W, 8):
            wob = math.sin((x + g["tick"] * 3) * 0.05) * 4
            pygame.draw.rect(screen, (255, 110, 24), (x, GROUND + 10 + wob, 8, H - GROUND))
            pygame.draw.rect(screen, (255, 220, 80), (x, GROUND + 10 + wob, 8, 2))
        shift = int(cam) % 60
        for left, right in g.get("ground_segments", []):
            sx, ex = int(left - cam), int(right - cam)
            if ex > 0 and sx < W:
                pygame.draw.rect(screen, th["ground"], (sx, GROUND, ex - sx, H - GROUND))
                pygame.draw.rect(screen, th["ground_top"], (sx, GROUND, ex - sx, 10))
                for bx in range(0, W + 60, 60):
                    lx = bx - shift
                    if sx < lx < ex:
                        pygame.draw.line(screen, th["brick_dark"], (lx, GROUND + 10), (lx, H), 2)
    else:
        pygame.draw.rect(screen, th["ground"], (0, GROUND, W, H - GROUND))
        pygame.draw.rect(screen, th["ground_top"], (0, GROUND, W, 10))
        shift = int(cam) % 60
        for bx in range(0, W + 60, 60):
            pygame.draw.line(screen, th["brick_dark"], (bx - shift, GROUND + 10), (bx - shift, H), 2)
    for bub in g["lava_bubbles"]:
        a = max(0.0, 1.0 - bub["t"] / bub["life"])
        pygame.draw.circle(screen, (255, 200, 80),
            (int(bub["x"] - cam), int(bub["y"])), max(1, int(bub["r"] * a)))

    px = g["exit_x"] - cam
    if 0 < px < W + 100:
        glow = pygame.Surface((80, 160), pygame.SRCALPHA)
        for rr in range(60, 0, -5):
            pulse = int(25 + 10 * math.sin(g["tick"] * 0.1))
            pygame.draw.circle(glow, (120, 240, 180, pulse), (40, 80), rr)
        screen.blit(glow, (px - 40, GROUND - 160))
        pygame.draw.rect(screen, (60, 200, 120), (px - 20, GROUND - 140, 40, 140), 3, border_radius=6)

    for pl in g["platforms"]:
        rr = pl.move(-cam, 0)
        pygame.draw.rect(screen, th["platform"], rr, border_radius=3)
        pygame.draw.rect(screen, th["platform_dark"], rr, 2, border_radius=3)
        for bx in range(rr.x + 16, rr.right - 8, 24):
            pygame.draw.line(screen, th["platform_dark"], (bx, rr.y + 4), (bx, rr.bottom - 3), 1)
        pygame.draw.rect(screen, th["accent"], (rr.x + 2, rr.y, max(0, rr.w - 4), 4))

    for gm in g["gems"]:
        draw_gem(gm, cam, g["tick"])
    for ap in g["apples_map"]:
        draw_apple(ap, cam)
    for hp in g["hearts"]:
        draw_heart(hp, cam)

    for em in g["embers"]:
        draw_sprite_anim("ember", 0, int(em[0] - cam) - 16, int(em[1]) - 16)

    for en in g["enemies"]:
        if en["type"] == "guard":
            draw_guard(en, cam, g["tick"])
        elif en["type"] == "bat":
            draw_bat(en, cam, g["tick"])
        elif en["type"] == "mage":
            draw_mage(en, cam, g["tick"])

    for fb in g["fireballs"]:
        x    = int(fb["x"] - cam)
        y    = int(fb["y"])
        glow = pygame.Surface((30, 30), pygame.SRCALPHA)
        for rr in range(15, 0, -3):
            pygame.draw.circle(glow, (255, 140, 40, int(60 * (1 - rr / 15))), (15, 15), rr)
        screen.blit(glow, (x - 15, y - 15))
        pygame.draw.circle(screen, (255, 120, 40), (x, y), 6)

    for sh in g["shots"]:
        sx = int(sh[0] - cam)
        pygame.draw.circle(screen, (200, 40, 40), (sx, int(sh[1])), 7)
        pygame.draw.circle(screen, (240, 90, 90), (sx - 2, int(sh[1]) - 2), 3)

    draw_boss(g, cam)
    draw_hero(g, cam)

    # Active sword slash arc in world space
    if g["state"] == "attacking":
        dmg = g.get("attack_damage", 1)
        reach = 64 if dmg >= 3 else (56 if dmg == 2 else 50)
        arc_rect = pygame.Rect(
            (p.right - cam - 16) if g["face"] > 0 else (p.left - cam - reach + 16),
            p.y - 4,
            reach,
            p.height + 8,
        )
        slash_col = (120, 240, 255) if dmg >= 3 else ((255, 215, 90) if dmg == 2 else (245, 245, 255))
        a0, a1 = (-1.35, 1.35) if g["face"] > 0 else (math.pi - 1.35, math.pi + 1.35)
        pygame.draw.arc(screen, slash_col, arc_rect, a0, a1, 4)
        inner_rect = arc_rect.inflate(-10, -10)
        if inner_rect.w > 4 and inner_rect.h > 4:
            pygame.draw.arc(screen, (255, 255, 255), inner_rect, a0 + 0.15, a1 - 0.15, 2)

    draw_effects(g, cam)
    draw_hud(g)

    if g["debug"]:
        draw_debug(g)


def draw_toast():
    if TOAST["timer"] > 0 and TOAST["text"]:
        TOAST["timer"] -= 1
        box = pygame.Surface((380, 42), pygame.SRCALPHA)
        box.fill((25, 18, 55, 220))
        pygame.draw.rect(box, GOLD, (0, 0, 380, 42), 2)
        txt = small.render(TOAST["text"], True, GOLD)
        box.blit(txt, (190 - txt.get_width() // 2, 12))
        screen.blit(box, (W - 400, 120))
