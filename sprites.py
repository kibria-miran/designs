"""
sprites.py — Sprite sheet & frame loader with expressive procedural fallback.
"""

import os
import math
import pygame

from config import SPRITE_DIR, screen
from save import SAVE

os.makedirs(SPRITE_DIR, exist_ok=True)

SPRITE_FRAMES = {
    "hero_idle": 4, "hero_run": 6, "hero_jump": 2, "hero_fall": 2,
    "hero_land": 2, "hero_attack1": 5, "hero_attack2": 5, "hero_attack3": 6,
    "hero_charge": 6, "hero_parry": 3, "hero_roll": 5, "hero_hurt": 3,
    "hero_death": 5, "hero_stealth": 3,
    "guard_walk": 4, "guard_telegraph": 2, "guard_attack": 3,
    "bat_hover": 4, "bat_dive": 2,
    "mage_walk": 4, "mage_charge": 4, "mage_fire": 2,
    "archer_walk": 4, "archer_charge": 4, "archer_fire": 2,
    "brute_walk": 4, "brute_telegraph": 2, "brute_attack": 3, "brute_stagger": 2,
    "boss_idle": 4, "boss_charge": 4, "boss_fire": 2, "boss_teleport": 3,
    "boss_telegraph": 2, "boss_attack": 3, "boss_stagger": 2,
    "gem": 8, "apple": 1, "heart": 1, "ember": 1,
}


def _draw_hero_frame(s, name, i, count):
    """Render an expressive procedural 64x64 frame for the given hero state."""
    t_norm = i / max(1, count - 1)

    if name == "hero_roll":
        angle = i * (2 * math.pi / max(1, count))
        pygame.draw.circle(s, (24, 105, 110), (32, 36), 17)
        pygame.draw.circle(s, (48, 175, 175), (32, 36), 15, 2)
        pygame.draw.circle(s, (232, 180, 128), (32 + int(math.cos(angle) * 7), 36 + int(math.sin(angle) * 7)), 6)
        pygame.draw.arc(s, (250, 210, 95), (12, 16, 40, 40), angle, angle + 2.0, 3)
        return

    bob = int(math.sin(i * 1.4) * 2) if name in ("hero_idle", "hero_run", "hero_stealth") else 0
    if name == "hero_jump":
        bob = -3
    elif name == "hero_fall":
        bob = 2
    elif name == "hero_hurt":
        bob = 1

    lean = 0
    if name == "hero_run":
        lean = 4
    elif name.startswith("hero_attack"):
        lean = 6
    elif name == "hero_hurt":
        lean = -5

    # Back & front legs
    stride = int(math.sin(i * (math.pi * 2 / max(1, count))) * 8) if name == "hero_run" else 0
    if name in ("hero_jump", "hero_fall"):
        leg_l = (23, 41, 8, 12)
        leg_r = (35, 38, 8, 11)
    else:
        leg_l = (23 + stride, 44, 8, 15)
        leg_r = (34 - stride, 44, 8, 15)

    pygame.draw.rect(s, (205, 205, 200), leg_l, border_radius=3)
    pygame.draw.rect(s, (242, 242, 238), leg_r, border_radius=3)

    # Vest and gold sash
    tx = 20 + lean
    ty = 24 + bob
    pygame.draw.rect(s, (34, 136, 138), (tx, ty, 24, 21), border_radius=4)
    pygame.draw.rect(s, (58, 172, 172), (tx + 2, ty + 2, 20, 5), border_radius=2)
    pygame.draw.rect(s, (238, 196, 82), (tx + 2, ty + 15, 20, 4))  # gold sash

    # Head, dark hair & green fez/cap
    hx = 32 + lean
    hy = 15 + bob
    pygame.draw.circle(s, (232, 180, 128), (hx, hy), 9)
    pygame.draw.circle(s, (42, 28, 26), (hx - 1, hy - 3), 9, draw_top_right=True, draw_top_left=True)
    pygame.draw.rect(s, (54, 194, 92), (hx - 8, hy - 12, 16, 5), border_radius=2)
    pygame.draw.rect(s, (25, 25, 30), (hx + 3, hy - 1, 2, 3))

    # Always-visible short sword in hand (non-attack states)
    if not name.startswith("hero_attack") and name not in ("hero_roll", "hero_parry"):
        sword_x = hx + 9
        sword_y = hy + 18 + bob
        pygame.draw.rect(s, (110, 70, 30), (sword_x - 1, sword_y - 2, 3, 5))
        pygame.draw.rect(s, (240, 200, 80), (sword_x - 3, sword_y + 3, 7, 2))
        pygame.draw.line(s, (245, 248, 255), (sword_x, sword_y + 5),
                         (sword_x + 1, sword_y + 14), 2)
        pygame.draw.line(s, (180, 190, 210), (sword_x + 1, sword_y + 5),
                         (sword_x + 2, sword_y + 14), 1)

    # State-specific weapon / aura effects
    if name.startswith("hero_attack"):
        tier = 3 if name.endswith("3") else (2 if name.endswith("2") else 1)
        reach = 14 + tier * 3 + int(t_norm * 5)
        # Scimitar blade & gold hilt
        pygame.draw.line(s, (240, 200, 80), (hx + 8, hy + 12), (hx + 14, hy + 10), 4)
        pygame.draw.line(s, (245, 248, 255), (hx + 14, hy + 10), (hx + 14 + reach, hy + 4 - tier * 2), 4)
        # Slash arc
        arc_color = (255, 235, 130) if tier < 3 else (120, 240, 255)
        pygame.draw.arc(s, arc_color, (24, 8, 36, 44), -0.9, 1.0, 2 + tier)
    elif name == "hero_parry":
        pygame.draw.circle(s, (180, 240, 255), (hx + 14, hy + 12), 14, 3)
    elif name == "hero_charge":
        r_orb = 5 + int(t_norm * 7)
        pygame.draw.circle(s, (255, 205, 70), (hx + 15, hy + 10), r_orb, 2)
    elif name == "hero_stealth":
        pygame.draw.circle(s, (90, 215, 255, 85), (32, 32), 25, 2)
        s.set_alpha(130)
    elif name == "hero_hurt":
        flash = pygame.Surface((64, 64), pygame.SRCALPHA)
        pygame.draw.circle(flash, (255, 65, 65, 115), (32, 32), 24)
        s.blit(flash, (0, 0))


def make_procedural_frames(name, count):
    """Generate procedural fallback frames for any sprite set."""
    frames = []
    for i in range(count):
        s = pygame.Surface((64, 64), pygame.SRCALPHA)
        if name.startswith("hero"):
            _draw_hero_frame(s, name, i, count)
        elif name.startswith("guard"):
            step = int(math.sin(i * 1.5) * 3) if "walk" in name else 0
            pygame.draw.rect(s, (42, 48, 76), (22 + step, 42, 8, 16), border_radius=2)
            pygame.draw.rect(s, (35, 40, 64), (35 - step, 42, 8, 16), border_radius=2)
            pygame.draw.rect(s, (96, 108, 142), (20, 20, 24, 23), border_radius=3)
            pygame.draw.rect(s, (215, 175, 65), (20, 32, 24, 4))
            pygame.draw.circle(s, (224, 174, 124), (32, 13), 8)
            pygame.draw.rect(s, (138, 148, 178), (22, 3, 20, 7), border_radius=2)
            if "telegraph" in name:
                pygame.draw.circle(s, (255, 70, 70, 120), (48, 26), 10)
            pygame.draw.line(s, (225, 230, 245), (44, 38), (50, 10), 3)
        elif name.startswith("bat"):
            flap = int(math.sin(i * 2.1) * 10)
            pygame.draw.ellipse(s, (68, 34, 92), (25, 24, 14, 18))
            pygame.draw.polygon(s, (116, 68, 150), [(26, 29), (5, 16 + flap), (10, 34), (25, 36)])
            pygame.draw.polygon(s, (116, 68, 150), [(38, 29), (59, 16 + flap), (54, 34), (39, 36)])
            pygame.draw.circle(s, (255, 75, 75), (29, 29), 2)
            pygame.draw.circle(s, (255, 75, 75), (35, 29), 2)
        elif name.startswith("mage"):
            pygame.draw.rect(s, (68, 34, 104), (20, 28, 24, 28), border_radius=4)
            pygame.draw.circle(s, (224, 174, 124), (32, 21), 8)
            pygame.draw.polygon(s, (92, 46, 145), [(17, 16), (32, 1), (47, 16)])
            pygame.draw.line(s, (158, 106, 52), (48, 54), (52, 8), 3)
            orb_col = (255, 210, 75) if "charge" in name else (140, 90, 225)
            pygame.draw.circle(s, orb_col, (52, 6), 5)
        elif name.startswith("archer"):
            step = int(math.sin(i * 1.5) * 3) if "walk" in name else 0
            pygame.draw.rect(s, (74, 52, 36), (23 + step, 42, 7, 16), border_radius=2)
            pygame.draw.rect(s, (62, 42, 28), (34 - step, 42, 7, 16), border_radius=2)
            pygame.draw.rect(s, (164, 118, 58), (21, 21, 22, 22), border_radius=3)
            pygame.draw.circle(s, (224, 174, 124), (32, 14), 8)
            pygame.draw.polygon(s, (186, 138, 62), [(21, 12), (32, 2), (43, 12)])
            pygame.draw.arc(s, (130, 78, 34), (38, 16, 14, 30), -1.2, 1.2, 3)
            if "charge" in name:
                pygame.draw.line(s, (240, 220, 140), (36, 31), (52, 31), 2)
        elif name.startswith("brute"):
            step = int(math.sin(i * 1.3) * 2) if "walk" in name else 0
            pygame.draw.rect(s, (46, 38, 44), (17 + step, 42, 11, 18), border_radius=3)
            pygame.draw.rect(s, (38, 30, 36), (35 - step, 42, 11, 18), border_radius=3)
            pygame.draw.rect(s, (124, 46, 46), (14, 16, 36, 28), border_radius=5)
            pygame.draw.rect(s, (215, 175, 70), (14, 34, 36, 5))
            pygame.draw.circle(s, (218, 166, 118), (32, 11), 9)
            pygame.draw.rect(s, (88, 92, 110), (20, 2, 24, 8), border_radius=2)
            if "stagger" not in name:
                pygame.draw.rect(s, (150, 158, 178), (44, 18, 10, 28), border_radius=3)
            if "telegraph" in name:
                pygame.draw.circle(s, (255, 80, 60, 130), (50, 24), 10)
        elif name.startswith("boss"):
            pygame.draw.rect(s, (86, 22, 128), (10, 30, 44, 32), border_radius=6)
            pygame.draw.rect(s, (220, 175, 65), (12, 46, 40, 4))
            pygame.draw.circle(s, (226, 176, 126), (32, 24), 10)
            pygame.draw.polygon(s, (154, 68, 214), [(10, 18), (32, 1), (54, 18)])
            pygame.draw.circle(s, (255, 205, 65), (54, 36), 7)
        elif name == "gem":
            pulse = 1.0 + 0.12 * math.sin(i * 0.8)
            r_x, r_y = int(12 * pulse), int(15 * pulse)
            pygame.draw.polygon(s, (110, 238, 255), [(32, 32 - r_y), (32 + r_x, 32), (32, 32 + r_y), (32 - r_x, 32)])
            pygame.draw.polygon(s, (225, 252, 255), [(32, 32 - r_y + 3), (32 + r_x - 3, 32), (32, 32), (32 - r_x + 3, 32)])
        elif name == "apple":
            pygame.draw.circle(s, (210, 38, 42), (32, 34), 13)
            pygame.draw.circle(s, (255, 110, 105), (27, 29), 4)
            pygame.draw.line(s, (68, 152, 44), (32, 21), (37, 14), 3)
        elif name == "heart":
            pygame.draw.circle(s, (228, 42, 64), (25, 28), 8)
            pygame.draw.circle(s, (228, 42, 64), (39, 28), 8)
            pygame.draw.polygon(s, (228, 42, 64), [(17, 31), (47, 31), (32, 51)])
            pygame.draw.circle(s, (255, 140, 150), (23, 26), 3)
        elif name == "ember":
            pygame.draw.circle(s, (255, 130, 35), (32, 32), 7)
            pygame.draw.circle(s, (255, 235, 130), (32, 32), 3)
        frames.append(s)
    return frames


def load_sprite_set(name, count):
    """Load a horizontal sprite sheet or individual frames, falling back to procedural art."""
    # 1. Optional horizontal sprite sheet: assets/sprites/<name>_sheet.png
    sheet_path = os.path.join(SPRITE_DIR, f"{name}_sheet.png")
    if os.path.exists(sheet_path) and count > 0:
        try:
            sheet = pygame.image.load(sheet_path).convert_alpha()
            fw = sheet.get_width() // count
            fh = sheet.get_height()
            if fw > 0 and fh > 0:
                return [sheet.subsurface((idx * fw, 0, fw, fh)).copy() for idx in range(count)]
        except Exception:
            pass

    # 2. Individual frames: assets/sprites/<name>_0.png ...
    frames = []
    for i in range(count):
        path = os.path.join(SPRITE_DIR, f"{name}_{i}.png")
        try:
            if os.path.exists(path):
                frames.append(pygame.image.load(path).convert_alpha())
            else:
                raise FileNotFoundError
        except Exception:
            return make_procedural_frames(name, count)
    return frames


SPRITES = {name: load_sprite_set(name, count) for name, count in SPRITE_FRAMES.items()}


def draw_sprite_anim(anim_name, frame_idx, x, y, flip=False, scale=1.0, tint=None):
    """Draw a sprite animation frame onto the global screen surface."""
    if not SAVE.get("use_sprites", True):
        return False
    frames = SPRITES.get(anim_name)
    if not frames:
        return False
    surf = frames[frame_idx % len(frames)]
    if flip:
        surf = pygame.transform.flip(surf, True, False)
    if scale != 1.0:
        surf = pygame.transform.scale(
            surf, (int(surf.get_width() * scale), int(surf.get_height() * scale))
        )
    if tint:
        surf = surf.copy()
        surf.fill(tint, special_flags=pygame.BLEND_RGBA_MULT)
    screen.blit(surf, (x, y))
    return True
