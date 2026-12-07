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
    JOYSTICKS, ENDLESS_KILL_GOAL, ENDLESS_THEME_FADE,
)
from themes import THEMES, BGS, FARS, GLOW, VIGNETTE, get_glow
from levels import LEVELS
from level_gen import theme_label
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


def draw_lantern(x, y, t, theme_name="desert"):
    scale = 1.0 + math.sin(t * 0.04) * 0.08
    glow_surf = get_glow(theme_name)
    glow_w = glow_surf.get_width()
    glow_h = glow_surf.get_height()
    # Slight scale animation without creating a new surface every frame on
    # small-scale changes: only smoothscale when scale differs enough to notice.
    if abs(scale - 1.0) > 0.03:
        gw = int(glow_w * scale)
        gh = int(glow_h * scale)
        glow_surf = pygame.transform.smoothscale(glow_surf, (gw, gh))
    hw = glow_surf.get_width() // 2
    hh = glow_surf.get_height() // 2
    screen.blit(glow_surf, (x - hw, y - hh))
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


def draw_archer(en, cam, t):
    r = en["r"]
    x, y = r.x - cam, r.y
    state = en["anim_state"].name
    frame = en["anim_state"].frame
    if draw_sprite_anim(f"archer_{state}", frame, x - 16, y - 8, flip=(en["d"] < 0)):
        if state == "charge":
            pygame.draw.line(screen, (255, 220, 100), (x + 16, y + 20), (x + 16 + en["d"] * 24, y + 20), 2)
        for i in range(en["max_hp"]):
            c = (240, 60, 60) if i < en["hp"] else (60, 20, 20)
            pygame.draw.rect(screen, c, (x + 6 + i * 10, y - 12, 6, 3))
        return
    col = (255, 255, 255) if en["flash"] > 0 else (164, 118, 58)
    pygame.draw.rect(screen, col, (x + 5, y + 14, 22, 24))
    pygame.draw.circle(screen, (220, 170, 120), (x + 16, y + 10), 8)
    for i in range(en["max_hp"]):
        c = (240, 60, 60) if i < en["hp"] else (60, 20, 20)
        pygame.draw.rect(screen, c, (x + 6 + i * 10, y - 12, 6, 3))


def draw_brute(en, cam, t):
    r = en["r"]
    x, y = r.x - cam, r.y
    state = en["anim_state"].name
    frame = en["anim_state"].frame
    if draw_sprite_anim(f"brute_{state}", frame, x - 12, y - 4, flip=(en["d"] < 0), scale=1.1):
        if state == "telegraph":
            pygame.draw.rect(screen, (255, 80, 60), r.move(-cam, 0), 3)
        elif state == "stagger":
            pygame.draw.rect(screen, (100, 220, 255), r.move(-cam, 0), 2)
        for i in range(en["max_hp"]):
            c = (240, 140, 40) if i < en["hp"] else (60, 20, 20)
            pygame.draw.rect(screen, c, (x + 2 + i * 10, y - 14, 7, 4))
        return
    col = (255, 255, 255) if en["flash"] > 0 else (124, 46, 46)
    pygame.draw.rect(screen, col, (x, y + 14, r.w, r.h - 14))
    pygame.draw.circle(screen, (220, 170, 120), (x + r.w // 2, y + 10), 10)
    for i in range(en["max_hp"]):
        c = (240, 140, 40) if i < en["hp"] else (60, 20, 20)
        pygame.draw.rect(screen, c, (x + 2 + i * 10, y - 14, 7, 4))


# =============================================================================
# SHADOW REALM ENEMIES
# =============================================================================

def draw_shadow_guard(en, cam, t):
    r = en["r"]
    x, y = r.x - cam, r.y
    state = en["anim_state"].name
    frame = en["anim_state"].frame
    if draw_sprite_anim(f"shadow_guard_{state}", frame, x - 16, y - 8, flip=(en["d"] < 0)):
        if state == "telegraph":
            pygame.draw.rect(screen, (255, 60, 60), r.move(-cam, 0), 3)
        # Phased indicator
        if en.get("phased", False):
            pygame.draw.rect(screen, (140, 100, 255, 128), r.move(-cam, 0).inflate(4, 4), 2)
        for i in range(en["max_hp"]):
            c = (240, 60, 60) if i < en["hp"] else (60, 20, 20)
            pygame.draw.rect(screen, c, (x + 6 + i * 10, y - 12, 6, 3))
        return
    walk = math.sin(t * 0.15 + en["phase"]) * 2 if state == "walk" else 0
    col = (255, 255, 255) if en["flash"] > 0 else (60, 40, 80)
    alpha = 128 if en.get("phased", False) else 255
    surf = pygame.Surface((r.w + 12, r.h + 8), pygame.SRCALPHA)
    pygame.draw.rect(surf, (*col, alpha), (6, 32 + walk, 8, 16))
    pygame.draw.rect(surf, (*col, alpha), (20, 32 - walk, 8, 16))
    pygame.draw.rect(surf, (*col, alpha), (4, 14, 26, 22))
    pygame.draw.circle(surf, (*col, alpha), (17, 10), 9)
    pygame.draw.rect(surf, (120, 100, 160, alpha), (7, 0, 20, 8))
    screen.blit(surf, (x - 6, y - 4))
    for i in range(en["max_hp"]):
        c = (240, 60, 60) if i < en["hp"] else (60, 20, 20)
        pygame.draw.rect(screen, c, (x + 6 + i * 10, y - 12, 6, 3))


def draw_wraith(en, cam, t):
    r = en["r"]
    x, y = r.x - cam, r.y
    state = en["anim_state"].name
    frame = en["anim_state"].frame
    if draw_sprite_anim(f"wraith_{state}", frame, x - 16, y - 8):
        return
    flap = math.sin(t * 0.25 + en["phase"]) * (10 if state != "dive" else 15)
    col = (255, 255, 255) if en["flash"] > 0 else (100, 80, 140)
    alpha = 180  # Wraiths are semi-transparent
    # Ghostly body
    pygame.draw.ellipse(screen, (*col, alpha), (x + 8, y + 4, 14, 22))
    # Tattered wings/cloak
    pygame.draw.polygon(screen, (*col, alpha),
        [(x + 12, y + 8), (x - 12, y - 4 + flap), (x - 16, y + 8), (x + 4, y + 14)])
    pygame.draw.polygon(screen, (*col, alpha),
        [(x + 18, y + 8), (x + 42, y - 4 + flap), (x + 46, y + 8), (x + 28, y + 14)])
    # Glowing eyes
    pygame.draw.circle(screen, (200, 150, 255), (int(x + 10), int(y + 12)), 4)
    pygame.draw.circle(screen, (200, 150, 255), (int(x + 20), int(y + 12)), 4)


def draw_shadow_mage(en, cam, t):
    r = en["r"]
    x, y = r.x - cam, r.y
    state = en["anim_state"].name
    frame = en["anim_state"].frame
    if draw_sprite_anim(f"shadow_mage_{state}", frame, x - 16, y - 8):
        if state == "charge":
            gs = 20 + int(math.sin(t * 0.3) * 4)
            glow = pygame.Surface((gs * 2, gs * 2), pygame.SRCALPHA)
            for rr in range(gs, 0, -3):
                pygame.draw.circle(glow, (180, 100, 255, 100), (gs, gs), rr)
            screen.blit(glow, (x + 36 - gs, y - 12 - gs))
        if en.get("phased", False):
            pygame.draw.rect(screen, (140, 100, 255, 128), r.move(-cam, 0).inflate(4, 4), 2)
        for i in range(en["max_hp"]):
            c = (240, 60, 60) if i < en["hp"] else (60, 20, 20)
            pygame.draw.rect(screen, c, (x + 6 + i * 10, y - 16, 6, 3))
        return
    col = (255, 255, 255) if en["flash"] > 0 else (60, 30, 100)
    alpha = 128 if en.get("phased", False) else 255
    pygame.draw.rect(screen, (*col, alpha), (x + 4, y + 20, 26, 30))
    pygame.draw.circle(screen, (*col, alpha), (x + 17, y + 12), 10)
    pygame.draw.polygon(screen, (120, 60, 180, alpha),
        [(x + 2, y + 4), (x + 17, y - 20), (x + 32, y + 4)])


def draw_shadow_brute(en, cam, t):
    r = en["r"]
    x, y = r.x - cam, r.y
    state = en["anim_state"].name
    frame = en["anim_state"].frame
    if draw_sprite_anim(f"shadow_brute_{state}", frame, x - 12, y - 4, flip=(en["d"] < 0), scale=1.1):
        if state == "telegraph":
            pygame.draw.rect(screen, (255, 80, 60), r.move(-cam, 0), 3)
        elif state == "stagger":
            pygame.draw.rect(screen, (100, 220, 255), r.move(-cam, 0), 2)
        if en.get("phased", False):
            pygame.draw.rect(screen, (140, 100, 255, 128), r.move(-cam, 0).inflate(4, 4), 2)
        for i in range(en["max_hp"]):
            c = (240, 140, 40) if i < en["hp"] else (60, 20, 20)
            pygame.draw.rect(screen, c, (x + 2 + i * 10, y - 14, 7, 4))
        return
    col = (255, 255, 255) if en["flash"] > 0 else (80, 40, 120)
    alpha = 128 if en.get("phased", False) else 255
    pygame.draw.rect(screen, (*col, alpha), (x, y + 14, r.w, r.h - 14))
    pygame.draw.circle(screen, (*col, alpha), (x + r.w // 2, y + 10), 12)
    # Shadow horns
    pygame.draw.polygon(screen, (*col, alpha),
        [(x + r.w // 2 - 14, y + 6), (x + r.w // 2 - 8, y - 14), (x + r.w // 2 - 2, y + 6)])
    pygame.draw.polygon(screen, (*col, alpha),
        [(x + r.w // 2 + 14, y + 6), (x + r.w // 2 + 8, y - 14), (x + r.w // 2 + 2, y + 6)])
    for i in range(en["max_hp"]):
        c = (240, 140, 40) if i < en["hp"] else (60, 20, 20)
        pygame.draw.rect(screen, c, (x + 2 + i * 10, y - 14, 7, 4))


# =============================================================================
# BONE WASTES ENEMIES
# =============================================================================

def draw_skeleton(en, cam, t):
    r = en["r"]
    x, y = r.x - cam, r.y
    state = en["anim_state"].name
    frame = en["anim_state"].frame
    if draw_sprite_anim(f"skeleton_{state}", frame, x - 16, y - 8, flip=(en["d"] < 0)):
        if state == "telegraph":
            pygame.draw.rect(screen, (255, 60, 60), r.move(-cam, 0), 3)
        elif state == "reform":
            pygame.draw.rect(screen, (200, 200, 100), r.move(-cam, 0), 2)
        for i in range(en["max_hp"]):
            c = (240, 60, 60) if i < en["hp"] else (60, 20, 20)
            pygame.draw.rect(screen, c, (x + 6 + i * 10, y - 12, 6, 3))
        return
    walk = math.sin(t * 0.18 + en["phase"]) * 3 if state == "walk" else 0
    col = (255, 255, 255) if en["flash"] > 0 else (200, 200, 190)
    # Skull
    pygame.draw.circle(screen, col, (x + 16, y + 10), 9)
    # Eye sockets
    pygame.draw.circle(screen, (30, 30, 30), (x + 12, y + 8), 3)
    pygame.draw.circle(screen, (30, 30, 30), (x + 20, y + 8), 3)
    # Jaw
    pygame.draw.rect(screen, col, (x + 11, y + 17, 10, 6))
    # Spine/ribs
    pygame.draw.rect(screen, col, (x + 14, y + 26 + walk, 4, 16))
    # Arms
    pygame.draw.rect(screen, col, (x + 2, y + 30 + walk, 10, 18))
    pygame.draw.rect(screen, col, (x + 20, y + 30 - walk, 10, 18))
    # Legs
    pygame.draw.rect(screen, col, (x + 8, y + 42 + walk, 6, 14))
    pygame.draw.rect(screen, col, (x + 18, y + 42 - walk, 6, 14))
    for i in range(en["max_hp"]):
        c = (240, 60, 60) if i < en["hp"] else (60, 20, 20)
        pygame.draw.rect(screen, c, (x + 6 + i * 10, y - 12, 6, 3))


def draw_bone_archer(en, cam, t):
    r = en["r"]
    x, y = r.x - cam, r.y
    state = en["anim_state"].name
    frame = en["anim_state"].frame
    if draw_sprite_anim(f"bone_archer_{state}", frame, x - 16, y - 8, flip=(en["d"] < 0)):
        if state == "charge":
            pygame.draw.line(screen, (200, 200, 100), (x + 16, y + 20), (x + 16 + en["d"] * 24, y + 20), 2)
        for i in range(en["max_hp"]):
            c = (240, 60, 60) if i < en["hp"] else (60, 20, 20)
            pygame.draw.rect(screen, c, (x + 6 + i * 10, y - 12, 6, 3))
        return
    col = (255, 255, 255) if en["flash"] > 0 else (190, 180, 160)
    # Skull
    pygame.draw.circle(screen, col, (x + 16, y + 10), 8)
    pygame.draw.circle(screen, (30, 30, 30), (x + 12, y + 8), 3)
    pygame.draw.circle(screen, (30, 30, 30), (x + 20, y + 8), 3)
    # Body
    pygame.draw.rect(screen, col, (x + 12, y + 20, 8, 22))
    # Bow
    pygame.draw.arc(screen, (160, 140, 100),
        (x + 16 + en["d"] * 14, y + 18, 24, 24), -1.0, 1.0, 3)
    for i in range(en["max_hp"]):
        c = (240, 60, 60) if i < en["hp"] else (60, 20, 20)
        pygame.draw.rect(screen, c, (x + 6 + i * 10, y - 12, 6, 3))


def draw_bone_mage(en, cam, t):
    r = en["r"]
    x, y = r.x - cam, r.y
    state = en["anim_state"].name
    frame = en["anim_state"].frame
    if draw_sprite_anim(f"bone_mage_{state}", frame, x - 16, y - 8):
        if state == "charge":
            gs = 20 + int(math.sin(t * 0.3) * 4)
            glow = pygame.Surface((gs * 2, gs * 2), pygame.SRCALPHA)
            for rr in range(gs, 0, -3):
                pygame.draw.circle(glow, (180, 170, 100, 100), (gs, gs), rr)
            screen.blit(glow, (x + 36 - gs, y - 12 - gs))
        for i in range(en["max_hp"]):
            c = (240, 60, 60) if i < en["hp"] else (60, 20, 20)
            pygame.draw.rect(screen, c, (x + 6 + i * 10, y - 16, 6, 3))
        return
    col = (255, 255, 255) if en["flash"] > 0 else (180, 170, 150)
    pygame.draw.rect(screen, col, (x + 4, y + 20, 26, 30))
    pygame.draw.circle(screen, col, (x + 17, y + 12), 10)
    pygame.draw.circle(screen, (30, 30, 30), (x + 13, y + 10), 3)
    pygame.draw.circle(screen, (30, 30, 30), (x + 21, y + 10), 3)
    # Bone staff
    pygame.draw.rect(screen, (160, 140, 100), (x + 30, y + 10, 6, 40))
    pygame.draw.polygon(screen, (180, 160, 80),
        [(x + 33, y + 6), (x + 27, y - 10), (x + 39, y - 10)])


def draw_bone_brute(en, cam, t):
    r = en["r"]
    x, y = r.x - cam, r.y
    state = en["anim_state"].name
    frame = en["anim_state"].frame
    if draw_sprite_anim(f"bone_brute_{state}", frame, x - 12, y - 4, flip=(en["d"] < 0), scale=1.1):
        if state == "telegraph":
            pygame.draw.rect(screen, (255, 80, 60), r.move(-cam, 0), 3)
        elif state == "stagger":
            pygame.draw.rect(screen, (100, 220, 255), r.move(-cam, 0), 2)
        elif state == "reform":
            pygame.draw.rect(screen, (200, 200, 100), r.move(-cam, 0), 2)
        for i in range(en["max_hp"]):
            c = (240, 140, 40) if i < en["hp"] else (60, 20, 20)
            pygame.draw.rect(screen, c, (x + 2 + i * 10, y - 14, 7, 4))
        return
    col = (255, 255, 255) if en["flash"] > 0 else (180, 160, 120)
    pygame.draw.rect(screen, col, (x, y + 14, r.w, r.h - 14))
    # Large skull
    pygame.draw.circle(screen, col, (x + r.w // 2, y + 10), 14)
    pygame.draw.circle(screen, (30, 30, 30), (x + r.w // 2 - 6, y + 6), 4)
    pygame.draw.circle(screen, (30, 30, 30), (x + r.w // 2 + 6, y + 6), 4)
    # Bone horns
    pygame.draw.polygon(screen, col,
        [(x + r.w // 2 - 20, y + 8), (x + r.w // 2 - 12, y - 18), (x + r.w // 2 - 4, y + 8)])
    pygame.draw.polygon(screen, col,
        [(x + r.w // 2 + 20, y + 8), (x + r.w // 2 + 12, y - 18), (x + r.w // 2 + 4, y + 8)])
    for i in range(en["max_hp"]):
        c = (240, 140, 40) if i < en["hp"] else (60, 20, 20)
        pygame.draw.rect(screen, c, (x + 2 + i * 10, y - 14, 7, 4))


# =============================================================================
# VOID BETWEEN ENEMIES
# =============================================================================

def draw_void_walker(en, cam, t):
    r = en["r"]
    x, y = r.x - cam, r.y
    state = en["anim_state"].name
    frame = en["anim_state"].frame
    if draw_sprite_anim(f"void_walker_{state}", frame, x - 16, y - 8, flip=(en["d"] < 0)):
        if state == "telegraph":
            pygame.draw.rect(screen, (255, 60, 60), r.move(-cam, 0), 3)
        elif state == "blink":
            pygame.draw.rect(screen, (180, 140, 255, 180), r.move(-cam, 0).inflate(4, 4), 2)
        for i in range(en["max_hp"]):
            c = (240, 60, 60) if i < en["hp"] else (60, 20, 20)
            pygame.draw.rect(screen, c, (x + 6 + i * 10, y - 12, 6, 3))
        return
    walk = math.sin(t * 0.2 + en["phase"]) * 2 if state == "walk" else 0
    col = (255, 255, 255) if en["flash"] > 0 else (140, 100, 200)
    alpha = 180 if en.get("blink_timer", 0) > 0 else 255
    pygame.draw.rect(screen, (*col, alpha), (x + 6, y + 32 + walk, 8, 16))
    pygame.draw.rect(screen, (*col, alpha), (x + 20, y + 32 - walk, 8, 16))
    pygame.draw.rect(screen, (*col, alpha), (x + 4, y + 14, 26, 22))
    pygame.draw.circle(screen, (*col, alpha), (x + 17, y + 10), 9)
    # Void mask
    pygame.draw.rect(screen, (60, 30, 100, alpha), (x + 7, y, 20, 8))
    # Void particles
    if en.get("blink_timer", 0) > 0:
        for i in range(4):
            px = x + random.randint(0, r.w)
            py = y + random.randint(0, r.h)
            pygame.draw.circle(screen, (180, 140, 255, 200), (px, py), random.randint(2, 4))
    for i in range(en["max_hp"]):
        c = (240, 60, 60) if i < en["hp"] else (60, 20, 20)
        pygame.draw.rect(screen, c, (x + 6 + i * 10, y - 12, 6, 3))


def draw_void_mage(en, cam, t):
    r = en["r"]
    x, y = r.x - cam, r.y
    state = en["anim_state"].name
    frame = en["anim_state"].frame
    if draw_sprite_anim(f"void_mage_{state}", frame, x - 16, y - 8):
        if state == "charge":
            gs = 20 + int(math.sin(t * 0.3) * 4)
            glow = pygame.Surface((gs * 2, gs * 2), pygame.SRCALPHA)
            for rr in range(gs, 0, -3):
                pygame.draw.circle(glow, (180, 120, 255, 100), (gs, gs), rr)
            screen.blit(glow, (x + 36 - gs, y - 12 - gs))
        elif state == "shift":
            pygame.draw.rect(screen, (180, 120, 255, 180), r.move(-cam, 0).inflate(4, 4), 2)
        for i in range(en["max_hp"]):
            c = (240, 60, 60) if i < en["hp"] else (60, 20, 20)
            pygame.draw.rect(screen, c, (x + 6 + i * 10, y - 16, 6, 3))
        return
    col = (255, 255, 255) if en["flash"] > 0 else (120, 80, 180)
    alpha = 200 if en.get("reality_shift_timer", 0) > 0 else 255
    pygame.draw.rect(screen, (*col, alpha), (x + 4, y + 20, 28, 30))
    pygame.draw.circle(screen, (*col, alpha), (x + 18, y + 12), 11)
    # Void crown
    for i in range(5):
        cx = x + 8 + i * 5
        pygame.draw.polygon(screen, (*col, alpha),
            [(cx, y + 6), (cx + 2, y - 8), (cx + 4, y + 6)])
    # Void orb
    pygame.draw.circle(screen, (180, 120, 255, 200), (x + 18, y + 36), 8)
    pygame.draw.circle(screen, (100, 60, 160, 150), (x + 18, y + 36), 4)


def draw_void_brute(en, cam, t):
    r = en["r"]
    x, y = r.x - cam, r.y
    state = en["anim_state"].name
    frame = en["anim_state"].frame
    if draw_sprite_anim(f"void_brute_{state}", frame, x - 12, y - 4, flip=(en["d"] < 0), scale=1.15):
        if state == "telegraph":
            pygame.draw.rect(screen, (255, 60, 60), r.move(-cam, 0), 3)
        elif state == "stagger":
            pygame.draw.rect(screen, (120, 240, 255), r.move(-cam, 0), 2)
        for i in range(en["max_hp"]):
            c = (240, 140, 40) if i < en["hp"] else (60, 20, 20)
            pygame.draw.rect(screen, c, (x + 2 + i * 10, y - 14, 7, 4))
        return
    col = (255, 255, 255) if en["flash"] > 0 else (80, 40, 140)
    pygame.draw.rect(screen, col, (x, y + 14, r.w, r.h - 14))
    pygame.draw.circle(screen, col, (x + r.w // 2, y + 10), 14)
    # Void crown
    for i in range(7):
        cx = x + r.w // 2 - 18 + i * 6
        h = 12 + abs(i - 3) * 6
        pygame.draw.polygon(screen, col,
            [(cx, y + 6), (cx + 3, y + 6 - h), (cx + 6, y + 6)])
    # Void energy core
    core_alpha = 100 + int(math.sin(t * 0.3 + en.get("void_charge", 0) * 0.5) * 50)
    pygame.draw.circle(screen, (180, 120, 255, core_alpha), (x + r.w // 2, y + r.h // 2), 16)
    for i in range(en["max_hp"]):
        c = (240, 140, 40) if i < en["hp"] else (60, 20, 20)
        pygame.draw.rect(screen, c, (x + 2 + i * 10, y - 14, 7, 4))


def draw_shield(g, cam):
    """Draw a visible buckler in front of the hero while shield_guard is active."""
    if not g.get("shield_guard"):
        return
    p = g["p"]
    cx = p.centerx - cam + g["face"] * 20
    cy = p.centery
    r = 18
    pygame.draw.circle(screen, (110, 70, 30), (cx, cy), r)
    pygame.draw.circle(screen, (150, 100, 45), (cx, cy), r, 2)
    pygame.draw.circle(screen, (240, 200, 80), (cx, cy), r - 4, 2)
    pygame.draw.circle(screen, (220, 180, 60), (cx, cy), 4)
    glow = pygame.Surface((r * 3, r * 3), pygame.SRCALPHA)
    for rr in range(r + 6, r, -2):
        pygame.draw.circle(glow, (120, 200, 255, 30), (r * 3 // 2, r * 3 // 2), rr)
    screen.blit(glow, (cx - r * 3 // 2, cy - r * 3 // 2))


def draw_boss(g, cam):
    b = g["boss"]
    if not b or (b["hp"] <= 0 and b["anim"].name != "die"):
        return
    r     = b["r"].move(-cam, 0)
    state = b["anim"].name
    frame = b["anim"].frame
    flip  = b.get("facing", -1) < 0
    if draw_sprite_anim(f"boss_{state}", frame, r.x - 16, r.y - 8, flip=flip, scale=1.8):
        if state in ("charge", "telegraph"):
            pygame.draw.rect(screen, (255, 80, 80), r, 3)
        elif state == "stagger":
            pygame.draw.rect(screen, (120, 240, 255), r, 3)
        if state == "teleport" and b["teleport_target"] is not None:
            tx = b["teleport_target"] - cam
            pygame.draw.circle(screen, (140, 100, 255), (int(tx), r.y + r.h // 2), 30, 2)
        if b["hp"] > 0:
            bar = pygame.Rect(r.x, r.y - 50, r.w, 8)
            pygame.draw.rect(screen, (60, 0, 0), bar)
            pygame.draw.rect(screen, (230, 50, 50),
                (bar.x, bar.y, int(bar.w * b["hp"] / b["max_hp"]), bar.h))
            pygame.draw.rect(screen, (255, 255, 255), bar, 1)
            nm = tiny.render(b.get("name", "BOSS"), True, GOLD)
            screen.blit(nm, nm.get_rect(center=(bar.centerx, bar.y - 10)))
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
    # (The old trailing scarf effect was removed at the player's request.)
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
    pygame.draw.circle(screen, (225, 170, 120), (x + 14, y + 12 + bob), 9)
    pygame.draw.rect(screen, (40, 30, 30),   (x + 5, y + 1  + bob, 18, 6))
    pygame.draw.rect(screen, (60, 190, 90),  (x + 5, y + 6  + bob, 18, 3))

    # Sword & Shield in hand
    f = 1 if face >= 0 else -1
    hand_x = x + (24 if f > 0 else 4)
    hand_y = y + 26 + bob
    # Sword blade + hilt
    swing_ang = -0.7 if g.get("state") == "attacking" else -0.25
    tip_x = hand_x + f * int(22 * math.cos(swing_ang))
    tip_y = hand_y + int(22 * math.sin(swing_ang))
    pygame.draw.line(screen, (220, 235, 250), (hand_x, hand_y), (tip_x, tip_y), 3)
    pygame.draw.line(screen, GOLD, (hand_x - f * 3, hand_y - 3), (hand_x + f * 3, hand_y + 3), 3)
    # Shield on opposite/front guard side
    sh_x = x + (26 if f > 0 else -6)
    sh_y = y + 18 + bob
    sh_rect = pygame.Rect(sh_x, sh_y, 10, 18)
    pygame.draw.rect(screen, (70, 130, 210), sh_rect, border_radius=4)
    pygame.draw.rect(screen, GOLD, sh_rect, 2, border_radius=4)
    if g.get("shield_guard"):
        pygame.draw.rect(screen, (130, 235, 255), sh_rect.inflate(6, 6), 2, border_radius=6)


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
        elif ef["kind"] == "label":
            txt = small.render(ef.get("text", ""), True, (255, 210, 95))
            txt.set_alpha(int(255 * a))
            screen.blit(txt, (x - txt.get_width() // 2, y - int(ef["t"] * 0.9)))
        elif ef["kind"] == "checkpoint":
            txt = small.render("CHECKPOINT", True, GREEN)
            txt.set_alpha(int(255 * a))
            screen.blit(txt, (x - txt.get_width() // 2, y - 36 - int(ef["t"] * 0.7)))


def draw_hud(g):
    # Endless mode has extended HUD
    if g.get("endless_mode"):
        panel = pygame.Surface((420, 100), pygame.SRCALPHA)
        pygame.draw.rect(panel, (12, 10, 38, 195), (0, 0, 420, 100), border_radius=8)
        pygame.draw.rect(panel, GOLD, (0, 0, 420, 100), 2, border_radius=8)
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
        screen.blit(font.render("x∞", True, GOLD), (44, 52))
        screen.blit(font.render(f"{g['score']:06d}", True, GOLD), (140, 52))

        if g["elapsed"] > 0:
            mins = int(g["elapsed"] // 60)
            secs = g["elapsed"] % 60
            screen.blit(small.render(f"{mins:02d}:{secs:05.2f}", True, GOLD), (330, 52))

        # Kill goal progress
        screen.blit(small.render(
            f"KILLS {g['kills']}/{ENDLESS_KILL_GOAL}", True, (255, 200, 120)),
            (64, 74))
        goal_bar = pygame.Rect(64, 91, 140, 5)
        pygame.draw.rect(screen, (55, 35, 15), goal_bar)
        pygame.draw.rect(screen, (255, 170, 60),
            (goal_bar.x, goal_bar.y,
             int(goal_bar.w * min(1.0, g['kills'] / max(1, ENDLESS_KILL_GOAL))),
             goal_bar.h))

        # Current biome / palette
        screen.blit(small.render(
            theme_label(g.get("theme", "dungeon")), True, (205, 195, 255)),
            (212, 74))

        # High score
        if g.get("high_score", 0) > 0:
            screen.blit(small.render(f"BEST: {g['high_score']:06d}", True, (200, 200, 100)), (300, 18))

        # Difficulty tier
        from difficulty import get_tier_name
        tier = get_tier_name(g["level_gen"].distance_traveled)
        screen.blit(small.render(f"Tier: {tier}", True, (180, 180, 220)), (300, 37))

        if g["replay_mode"]:
            rb = small.render("REPLAY PLAYBACK", True, GREEN)
            screen.blit(rb, (W // 2 - rb.get_width() // 2, 16))
    else:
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
    cd_panel = pygame.Surface((190, 74), pygame.SRCALPHA)
    pygame.draw.rect(cd_panel, (12, 10, 38, 165), (0, 0, 190, 74), border_radius=6)
    pygame.draw.rect(cd_panel, (120, 100, 160, 150), (0, 0, 190, 74), 1, border_radius=6)
    screen.blit(cd_panel, (W - 210, ry - 6))
    screen.blit(small.render("I ROLL", True, GREEN if g["roll_cd"] <= 0 else (100, 100, 100)), (W - 198, ry))
    if not g.get("stealth_unlocked", True):
        st_lbl, st_col = "S STEALTH (L3)", (90, 90, 110)
    elif g["stealth"] > 0:
        from combat import in_lantern_light
        if in_lantern_light(g, g["p"]):
            st_lbl, st_col = "S EXPOSED!", (255, 160, 60)
        else:
            st_lbl, st_col = "S HIDDEN", (110, 235, 255)
    else:
        st_lbl, st_col = "S STEALTH", BLUE
    screen.blit(small.render(st_lbl, True, st_col), (W - 198, ry + 22))
    screen.blit(small.render("L PARRY", True, GOLD if g["parry_cd"] <= 0 else (100, 100, 100)), (W - 198, ry + 44))

    if g.get("stealth_level"):
        badge_txt = "ALARM TRIGGERED!" if g.get("alarm") else "STEALTH BONUS READY"
        badge_col = (255, 90, 90) if g.get("alarm") else GREEN
        b_surf = small.render(badge_txt, True, badge_col)
        screen.blit(b_surf, (W // 2 - b_surf.get_width() // 2, 18))

    lv = LEVELS[g["level"]]
    if g["tick"] < 240 and lv.get("teach") and not g.get("endless_mode"):
        ban = pygame.Surface((520, 32), pygame.SRCALPHA)
        pygame.draw.rect(ban, (14, 12, 36, 185), (0, 0, 520, 32), border_radius=6)
        pygame.draw.rect(ban, GOLD, (0, 0, 520, 32), 1, border_radius=6)
        bt = small.render(lv["teach"], True, GOLD)
        ban.blit(bt, bt.get_rect(center=(260, 16)))
        screen.blit(ban, (W // 2 - 260, 54))

    hint_bg = pygame.Surface((620, 22), pygame.SRCALPHA)
    pygame.draw.rect(hint_bg, (10, 8, 28, 150), (0, 0, 620, 22), border_radius=4)
    screen.blit(hint_bg, (6, H - 25))
    hint = small.render(
        "WASD/Arrows move  J sword  L parry  K apple  I roll  S stealth  ESC pause",
        True, (200, 200, 220))
    screen.blit(hint, (12, H - 22))


def get_camera(g):
    """Endless runs follow the hero both ways; campaigns use the same follow cam."""
    if g.get("endless_mode"):
        return clamp(g.get("cam_x", 0), -W, max(0, g["world"] - W))
    return clamp(g["p"].x - W // 3, 0, g["world"] - W)


def current_theme(g, cam=None):
    """Palette key for the camera view: biome-driven in endless, level in campaign."""
    if g.get("endless_mode") and g.get("level_gen"):
        if cam is None:
            cam = get_camera(g)
        return g["level_gen"].get_theme_at(int(cam + W // 2))
    return LEVELS[g["level"]]["theme"]


def draw_debug(g):
    p   = g["p"]
    cam = get_camera(g)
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

def draw_world(g, hud=True):
    p   = g["p"]
    cam = get_camera(g)
    if g["shake"] > 0:
        cam += random.randint(-4, 4)
        g["shake"] -= 1

    theme = current_theme(g, cam)
    th    = THEMES[theme]
    bg    = BGS[theme]
    far   = FARS[theme]
    off1  = int(cam * 0.05) % W
    off2  = int(cam * 0.2) % W

    prev = g.get("prev_theme")
    fade = g.get("theme_fade", 0)
    if g.get("endless_mode") and prev and prev != theme and fade > 0:
        # Endless biome transition: keep the old backdrop underneath and
        # dissolve the new palette over it.
        pbg = BGS.get(prev, bg)
        pfar = FARS.get(prev, far)
        screen.blit(pbg, (-off1, 0))
        screen.blit(pbg, (W - off1, 0))
        screen.blit(pfar, (-off2, 0))
        screen.blit(pfar, (W - off2, 0))
        alpha = int(255 * (1.0 - max(0, fade) / float(ENDLESS_THEME_FADE)))
        alpha = max(0, min(255, alpha))
        bg.set_alpha(alpha)
        far.set_alpha(alpha)
        screen.blit(bg, (-off1, 0))
        screen.blit(bg, (W - off1, 0))
        screen.blit(far, (-off2, 0))
        screen.blit(far, (W - off2, 0))
        bg.set_alpha(255)
        far.set_alpha(None)
    else:
        screen.blit(bg, (-off1, 0))
        screen.blit(bg, (W - off1, 0))
        screen.blit(far, (-off2, 0))
        screen.blit(far, (W - off2, 0))

    for cx in range(-1, 9):
        bx = cx * 220 - int(cam * 0.4) % 220
        draw_chain(bx,       0,      300,    g["tick"], cx)
        draw_chain(bx + 100, 200,    GROUND, g["tick"], cx + 3)

    for cx in range(-1, 8):
        lx = cx * 300 - int(cam * 0.35) % 300 + 120
        draw_lantern(lx, 80, g["tick"], theme)

    is_lava = LEVELS[g["level"]].get("lava", False) or g.get("lava_floor_active", False)
    if g.get("endless_mode"):
        # Procedural ground only exists on generated ground segments.
        pygame.draw.rect(screen, (10, 8, 24), (0, GROUND, W, H - GROUND))
        shift = int(cam) % 60
        for left, right in g.get("ground_segments", []):
            sx, ex = int(left - cam), int(right - cam)
            if ex <= 0 or sx >= W:
                continue
            pygame.draw.rect(screen, th["ground"], (sx, GROUND, ex - sx, H - GROUND))
            pygame.draw.rect(screen, th["ground_top"], (sx, GROUND, ex - sx, 10))
            for bx in range(0, W + 60, 60):
                lx = bx - shift
                if sx < lx < ex:
                    pygame.draw.line(screen, th["brick_dark"],
                                     (lx, GROUND + 10), (lx, H), 2)
    elif is_lava:
        # Lava fills the pit (or throne floor in phase 2); only explicit ground segments are solid unless phase 2 overrides floor.
        pygame.draw.rect(screen, (45, 15, 20), (0, GROUND, W, H - GROUND))
        for x in range(0, W, 8):
            wob = math.sin((x + g["tick"] * 3) * 0.05) * 4
            pygame.draw.rect(screen, (255, 110, 24), (x, GROUND + 10 + wob, 8, H - GROUND))
            pygame.draw.rect(screen, (255, 220, 80), (x, GROUND + 10 + wob, 8, 2))
        shift = int(cam) % 60
        if not g.get("lava_floor_active", False):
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

    # Lantern light zones (for stealth levels)
    for vz in g.get("vision_zones", ()):
        if "radius" in vz:
            vx, vy, vr = int(vz["x"] - cam), int(vz["y"]), int(vz["radius"])
            if -vr <= vx <= W + vr:
                glow = pygame.Surface((vr * 2, vr * 2), pygame.SRCALPHA)
                pygame.draw.circle(glow, (255, 210, 100, 42), (vr, vr), vr)
                pygame.draw.circle(glow, (255, 230, 140, 75), (vr, vr), vr, 2)
                screen.blit(glow, (vx - vr, vy - vr))
                pygame.draw.line(screen, (120, 80, 40), (vx, vy - vr), (vx, vy - 12), 2)
                pygame.draw.circle(screen, (255, 230, 130), (vx, vy - 8), 7)

    # Checkpoints
    for cp in g["checkpoints"]:
        cx = int(cp - cam)
        if -40 <= cx <= W + 40:
            active = cp <= g["last_checkpoint"]
            pygame.draw.line(screen, (180, 150, 90), (cx, GROUND - 64), (cx, GROUND), 3)
            flag_col = GREEN if active else (160, 120, 70)
            pygame.draw.polygon(screen, flag_col, [(cx, GROUND - 64), (cx + 26, GROUND - 54), (cx, GROUND - 42)])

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

    # Collapsing platforms
    for cp in g.get("collapsing_platforms", ()):
        if cp["state"] == "fallen":
            continue
        jitter = random.randint(-2, 2) if cp["state"] == "shaking" else 0
        rr = cp["rect"].move(-cam + jitter, 0)
        col = (210, 120, 60) if cp["state"] == "shaking" else (150, 100, 70)
        pygame.draw.rect(screen, col, rr, border_radius=3)
        pygame.draw.rect(screen, (60, 30, 20), rr, 2, border_radius=3)
        pygame.draw.line(screen, (255, 200, 120), (rr.x + 6, rr.y + 4), (rr.right - 6, rr.bottom - 4), 1)

    # Moving platforms (caravan carts / camels)
    for mp in g.get("moving_platforms", ()):
        rr = mp["rect"].move(-cam, 0)
        pygame.draw.rect(screen, (158, 104, 52), rr, border_radius=4)
        pygame.draw.rect(screen, GOLD, (rr.x + 2, rr.y, max(0, rr.w - 4), 4))
        pygame.draw.rect(screen, (72, 42, 22), rr, 2, border_radius=4)
        if mp.get("style") == "cart":
            pygame.draw.circle(screen, (88, 56, 30), (rr.x + 18, rr.bottom + 4), 7, 2)
            pygame.draw.circle(screen, (88, 56, 30), (rr.right - 18, rr.bottom + 4), 7, 2)

    # Spikes
    for sp in g.get("spikes", ()):
        sr = sp.move(-cam, 0)
        if sr.right < 0 or sr.left > W:
            continue
        step = 12
        for sx in range(sr.left, sr.right - 4, step):
            pts = [(sx, sr.bottom), (sx + step // 2, sr.top), (min(sr.right, sx + step), sr.bottom)]
            pygame.draw.polygon(screen, (190, 200, 215), pts)
            pygame.draw.polygon(screen, (75, 80, 95), pts, 1)

    # Boss arena barrier: the player cannot run past a living milestone boss.
    if (g.get("endless_mode") and g.get("boss")
            and g["boss"]["hp"] > 0 and g.get("boss_wall_x") is not None):
        wx = int(g["boss_wall_x"] - cam)
        if -20 <= wx <= W + 20:
            pulse = 120 + int(80 * math.sin(g["tick"] * 0.2))
            wall = pygame.Surface((18, GROUND), pygame.SRCALPHA)
            wall.fill((255, 70, 70, 45))
            pygame.draw.rect(wall, (255, 120, 90, pulse), (6, 0, 3, GROUND))
            pygame.draw.rect(wall, (255, 220, 160, 160), (2, 0, 1, GROUND))
            screen.blit(wall, (wx - 9, 0))
            for yy in range(0, GROUND, 28):
                off = int(12 * math.sin(math.radians(yy) + g["tick"] * 0.15))
                pygame.draw.circle(screen, (255, 190, 120), (wx + off, yy), 2)

    for gm in g["gems"]:
        draw_gem(gm, cam, g["tick"])
    for ap in g["apples_map"]:
        draw_apple(ap, cam)
    for hp in g["hearts"]:
        draw_heart(hp, cam)

    for em in g["embers"]:
        draw_sprite_anim("ember", 0, int(em[0] - cam) - 16, int(em[1]) - 16)

    # Guard vision cones in stealth levels
    if g.get("stealth_level"):
        for en in g["enemies"]:
            if en["type"] == "guard" and en["state"] == "patrol":
                cx = en["r"].centerx - cam
                cy = en["r"].centery
                tip_x = cx + en["d"] * 220
                cone = pygame.Surface((W, H), pygame.SRCALPHA)
                cone_col = (255, 80, 80, 55) if g.get("alarm") else (255, 230, 110, 48)
                pygame.draw.polygon(cone, cone_col, [(cx, cy - 12), (tip_x, cy - 64), (tip_x, cy + 64), (cx, cy + 12)])
                screen.blit(cone, (0, 0))

    for en in g["enemies"]:
        if en["type"] == "guard":
            draw_guard(en, cam, g["tick"])
        elif en["type"] == "bat":
            draw_bat(en, cam, g["tick"])
        elif en["type"] == "mage":
            draw_mage(en, cam, g["tick"])
        elif en["type"] == "archer":
            draw_archer(en, cam, g["tick"])
        elif en["type"] == "brute":
            draw_brute(en, cam, g["tick"])
        # Alert marker: this enemy has noticed the hero and will give chase.
        if en.get("alerted"):
            ex = en["r"].centerx - cam
            if -20 <= ex <= W + 20:
                mark = small.render("!", True, (255, 90, 60))
                screen.blit(mark, (ex - mark.get_width() // 2, en["r"].top - 20))

    for fb in g["fireballs"]:
        x    = int(fb["x"] - cam)
        y    = int(fb["y"])
        if fb.get("kind") == "arrow":
            ang = math.atan2(fb["vy"], fb["vx"])
            ex = int(x - math.cos(ang) * 14)
            ey = int(y - math.sin(ang) * 14)
            col = (120, 240, 255) if fb.get("reflected") else (235, 200, 120)
            pygame.draw.line(screen, col, (ex, ey), (x, y), 3)
            pygame.draw.circle(screen, (255, 255, 255), (x, y), 2)
        else:
            glow = pygame.Surface((30, 30), pygame.SRCALPHA)
            gcol = (100, 230, 255) if fb.get("reflected") else (255, 140, 40)
            for rr in range(15, 0, -3):
                pygame.draw.circle(glow, (*gcol, int(60 * (1 - rr / 15))), (15, 15), rr)
            screen.blit(glow, (x - 15, y - 15))
            pygame.draw.circle(screen, gcol, (x, y), 6)

    for sh in g["shots"]:
        sx = int(sh[0] - cam)
        pygame.draw.circle(screen, (200, 40, 40), (sx, int(sh[1])), 7)
        pygame.draw.circle(screen, (240, 90, 90), (sx - 2, int(sh[1]) - 2), 3)

    draw_boss(g, cam)
    draw_hero(g, cam)
    draw_shield(g, cam)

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

    # Sandstorm limited visibility overlay (Dune Caravan set-piece)
    storm = g.get("sandstorm")
    if storm and storm[0] <= p.x <= storm[1]:
        fog = pygame.Surface((W, H), pygame.SRCALPHA)
        fog.fill((176, 124, 62, 145))
        px_s = int(p.centerx - cam)
        py_s = int(p.centery)
        pygame.draw.circle(fog, (176, 124, 62, 40), (px_s, py_s), 210)
        pygame.draw.circle(fog, (0, 0, 0, 0), (px_s, py_s), 130)
        for i in range(18):
            sx = (g["tick"] * 11 + i * 73) % (W + 80) - 40
            sy = (i * 47 + g["tick"] * 2) % H
            pygame.draw.line(fog, (238, 198, 130, 170), (sx, sy), (sx - 28, sy + 6), 2)
        screen.blit(fog, (0, 0))
        st_warn = small.render("SANDSTORM! KEEP MOVING", True, (255, 225, 150))
        screen.blit(st_warn, (W // 2 - st_warn.get_width() // 2, 18))

    # Limbo vignette: single cached SRCALPHA blit, essentially free
    if VIGNETTE is not None:
        screen.blit(VIGNETTE, (0, 0))

    if hud:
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
