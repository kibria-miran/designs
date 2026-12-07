"""
themes.py — Limbo-inspired silhouette palette with fully cached surfaces.

Art direction: dark near-monochrome silhouettes, desaturated mid tones,
warm accent glow (lanterns / fire), and preserved bright combat cues for
telegraph warnings, parry flashes, and guard vision cones.

Performance rules:
  • Zero per-frame SRCALPHA surface creation or smoothscale calls.
  • Sky gradients, parallax layers, and the vignette are built once at
    startup (or on resize) and blitted as plain surfaces.
  • GLOW is a single pre-rendered radial sprite reused every frame.
"""

import math
import random
import pygame
from config import W, H

# ---------------------------------------------------------------------------
# Theme palettes
# Each theme has ALL keys that drawing.py and themes.py itself need.
# Keys consumed by drawing.py: ground, ground_top, brick_dark,
#                               platform, platform_dark, accent
# Keys used only inside themes.py to build BGS: sky_top, sky_bot,
#                                                brick, brick_hi
# Extra readability keys (combat code): telegraph, parry_flash,
#                                        vision_cone, hit_flash, stagger
# ---------------------------------------------------------------------------

THEMES = {
    # -- 1. Dungeon Depths ---------------------------------------------------
    "dungeon": {
        # Sky / backdrop
        "sky_top":       (22, 18, 32),
        "sky_bot":       (38, 32, 52),
        # Masonry blocks in the BG bake
        "brick":         (30, 26, 42),
        "brick_hi":      (46, 40, 60),
        "brick_dark":    (14, 12, 22),
        # Ground fill & cap
        "ground":        (16, 14, 24),
        "ground_top":    (28, 24, 40),
        # Platforms
        "platform":      (34, 30, 48),
        "platform_dark": (18, 15, 28),
        # Accent: cool blue-violet lantern glow
        "accent":        (110, 95, 170),
        "glow":          (130, 110, 200),
        # Combat readability (kept bright over dark silhouettes)
        "telegraph":     (255, 72, 56),
        "parry_flash":   (120, 245, 255),
        "vision_cone":   (255, 212, 84),
        "hit_flash":     (255, 255, 255),
        "stagger":       (110, 195, 255),
    },

    # -- 2. Lava Escape ------------------------------------------------------
    "lava": {
        "sky_top":       (28, 10, 12),
        "sky_bot":       (52, 20, 18),
        "brick":         (40, 18, 20),
        "brick_hi":      (60, 28, 26),
        "brick_dark":    (18, 8, 10),
        "ground":        (20, 10, 12),
        "ground_top":    (38, 18, 16),
        "platform":      (44, 22, 20),
        "platform_dark": (22, 10, 10),
        # Accent: ember orange
        "accent":        (210, 90, 30),
        "glow":          (255, 110, 28),
        "telegraph":     (255, 72, 56),
        "parry_flash":   (120, 245, 255),
        "vision_cone":   (255, 212, 84),
        "hit_flash":     (255, 255, 255),
        "stagger":       (110, 195, 255),
    },

    # -- 3. Bazaar by Night --------------------------------------------------
    "market": {
        "sky_top":       (18, 16, 28),
        "sky_bot":       (32, 28, 46),
        "brick":         (26, 22, 36),
        "brick_hi":      (40, 34, 52),
        "brick_dark":    (12, 10, 18),
        "ground":        (20, 16, 28),
        "ground_top":    (34, 28, 44),
        "platform":      (36, 30, 50),
        "platform_dark": (16, 13, 24),
        # Accent: teal lantern
        "accent":        (60, 170, 160),
        "glow":          (80, 200, 190),
        "telegraph":     (255, 72, 56),
        "parry_flash":   (120, 245, 255),
        "vision_cone":   (255, 212, 84),
        "hit_flash":     (255, 255, 255),
        "stagger":       (110, 195, 255),
    },

    # -- 4. Dune Caravan -----------------------------------------------------
    "desert": {
        "sky_top":       (38, 30, 22),
        "sky_bot":       (58, 44, 30),
        "brick":         (48, 36, 24),
        "brick_hi":      (64, 50, 34),
        "brick_dark":    (22, 16, 10),
        "ground":        (28, 20, 12),
        "ground_top":    (46, 34, 20),
        "platform":      (50, 38, 24),
        "platform_dark": (24, 17, 10),
        # Accent: desert lantern gold
        "accent":        (200, 150, 60),
        "glow":          (240, 190, 90),
        "telegraph":     (255, 72, 56),
        "parry_flash":   (120, 245, 255),
        "vision_cone":   (255, 212, 84),
        "hit_flash":     (255, 255, 255),
        "stagger":       (110, 195, 255),
    },

    # -- 5. Palace Rooftops --------------------------------------------------
    "palace": {
        "sky_top":       (20, 16, 36),
        "sky_bot":       (36, 30, 56),
        "brick":         (28, 24, 48),
        "brick_hi":      (44, 36, 68),
        "brick_dark":    (12, 10, 24),
        "ground":        (20, 16, 36),
        "ground_top":    (36, 28, 56),
        "platform":      (38, 30, 58),
        "platform_dark": (16, 12, 30),
        # Accent: gold ornamental
        "accent":        (190, 155, 70),
        "glow":          (230, 195, 100),
        "telegraph":     (255, 72, 56),
        "parry_flash":   (120, 245, 255),
        "vision_cone":   (255, 212, 84),
        "hit_flash":     (255, 255, 255),
        "stagger":       (110, 195, 255),
    },

    # -- 6. Throne Room ------------------------------------------------------
    "throne": {
        "sky_top":       (16, 8, 20),
        "sky_bot":       (34, 16, 36),
        "brick":         (28, 12, 30),
        "brick_hi":      (44, 20, 46),
        "brick_dark":    (10, 5, 12),
        "ground":        (18, 8, 20),
        "ground_top":    (32, 14, 34),
        "platform":      (36, 16, 38),
        "platform_dark": (14, 6, 16),
        # Accent: deep violet-gold
        "accent":        (180, 130, 60),
        "glow":          (220, 170, 80),
        "telegraph":     (255, 72, 56),
        "parry_flash":   (120, 245, 255),
        "vision_cone":   (255, 212, 84),
        "hit_flash":     (255, 255, 255),
        "stagger":       (110, 195, 255),
    },

    # -- 7. Shadow Realm (Dark Fantasy/Gothic) -------------------------------
    "shadow": {
        "sky_top":       (8, 4, 16),
        "sky_bot":       (20, 10, 28),
        "brick":         (18, 10, 24),
        "brick_hi":      (30, 16, 36),
        "brick_dark":    (6, 3, 10),
        "ground":        (12, 6, 18),
        "ground_top":    (22, 12, 28),
        "platform":      (26, 14, 32),
        "platform_dark": (10, 5, 14),
        # Accent: cold moonlight / ghostly blue
        "accent":        (100, 130, 200),
        "glow":          (140, 170, 255),
        "telegraph":     (255, 72, 56),
        "parry_flash":   (180, 255, 255),
        "vision_cone":   (180, 140, 255),
        "hit_flash":     (255, 255, 255),
        "stagger":       (140, 200, 255),
    },

    # -- 8. Bone Wastes (Plane of Death) ------------------------------------
    "bone": {
        "sky_top":       (24, 20, 16),
        "sky_bot":       (40, 32, 24),
        "brick":         (34, 28, 22),
        "brick_hi":      (52, 42, 32),
        "brick_dark":    (14, 12, 10),
        "ground":        (20, 18, 14),
        "ground_top":    (36, 30, 22),
        "platform":      (40, 34, 26),
        "platform_dark": (18, 15, 12),
        # Accent: sickly green / bone white
        "accent":        (160, 190, 90),
        "glow":          (200, 230, 110),
        "telegraph":     (255, 72, 56),
        "parry_flash":   (180, 255, 255),
        "vision_cone":   (200, 255, 120),
        "hit_flash":     (255, 255, 255),
        "stagger":       (160, 255, 140),
    },

    # -- 9. Void Between (Plane of Nothingness) ------------------------------
    "void": {
        "sky_top":       (4, 2, 8),
        "sky_bot":       (12, 6, 18),
        "brick":         (10, 6, 14),
        "brick_hi":      (18, 10, 22),
        "brick_dark":    (2, 1, 4),
        "ground":        (6, 3, 10),
        "ground_top":    (14, 8, 18),
        "platform":      (16, 10, 20),
        "platform_dark": (6, 4, 10),
        # Accent: void purple / cosmic
        "accent":        (140, 80, 200),
        "glow":          (180, 120, 255),
        "telegraph":     (255, 72, 56),
        "parry_flash":   (220, 180, 255),
        "vision_cone":   (200, 150, 255),
        "hit_flash":     (255, 255, 255),
        "stagger":       (180, 140, 255),
    },
}


# ---------------------------------------------------------------------------
# Surface builder utilities  (all called only at startup / resize)
# ---------------------------------------------------------------------------

def _lerp_col(c1, c2, t):
    t = max(0.0, min(1.0, t))
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t),
    )


def _build_sky(name, pal, width, height):
    """Vertical gradient + dark masonry bake (replaces the old per-module loop)."""
    rng = random.Random(hash(tuple(pal["sky_top"])) & 0xFFFFFFFF)
    surf = pygame.Surface((width, height))

    # Sky gradient
    for y in range(height):
        pygame.draw.line(surf, _lerp_col(pal["sky_top"], pal["sky_bot"], y / max(1, height - 1)),
                         (0, y), (width, y))

    # Dark silhouette masonry (Limbo: very low contrast, nearly invisible bricks)
    bh, bw = 28, 64
    for row in range(height // bh + 2):
        y0 = row * bh
        offset = (row * (bw // 2)) % bw
        for col in range(-1, width // bw + 2):
            x0 = col * bw + offset
            shade = rng.randint(-3, 3)
            c = tuple(max(0, min(255, v + shade)) for v in pal["brick"])
            pygame.draw.rect(surf, c, (x0, y0, bw - 2, bh - 2), border_radius=2)
            pygame.draw.line(surf, pal["brick_hi"],
                             (x0 + 1, y0 + 1), (x0 + bw - 4, y0 + 1), 1)
            pygame.draw.line(surf, pal["brick_dark"],
                             (x0, y0 + bh - 2), (x0 + bw - 2, y0 + bh - 2), 2)

    # Sparse stars / embers kept as tiny bright dots for depth
    for _ in range(30):
        sx = rng.randint(0, width - 1)
        sy = rng.randint(8, height - 120)
        sr = rng.choice([1, 1, 2])
        # Lava theme gets warm ember sparks; everything else gets cold stars
        sc = (200, 90, 40) if pal["sky_bot"][0] > pal["sky_bot"][2] else (180, 180, 210)
        pygame.draw.circle(surf, sc, (sx, sy), sr)

    return surf


def _build_far(name, pal, width, height):
    """Silhouette architecture layer — dark shapes, no colour, cached once."""
    far = pygame.Surface((width, height), pygame.SRCALPHA)

    if name == "dungeon":
        for x in range(24, width, 160):
            pygame.draw.rect(far, (*pal["brick"], 175), (x, 120, 56, 280))
            pygame.draw.rect(far, (*pal["brick_hi"], 185), (x + 8, 120, 8, 280))
            pygame.draw.arc(far, (*pal["brick_hi"], 200),
                            (x - 16, 76, 88, 110), 0, math.pi, 6)

    elif name == "lava":
        for x in range(10, width, 120):
            pygame.draw.polygon(far, (*pal["brick"], 190),
                                [(x, 420), (x + 42, 195), (x + 96, 420)])
            pygame.draw.polygon(far, (*pal["brick_hi"], 140),
                                [(x + 42, 195), (x + 56, 250), (x + 36, 260)])

    elif name == "market":
        for x in range(16, width, 160):
            pygame.draw.rect(far, (*pal["brick"], 185), (x, 220, 124, 200))
            pygame.draw.polygon(far, (*pal["brick_hi"], 175),
                                [(x - 8, 220), (x + 62, 186), (x + 132, 220)])
            # Lantern dot at arch apex
            pygame.draw.circle(far, (*pal["accent"], 160), (x + 62, 246), 5)

    elif name == "desert":
        for x in range(-40, width + 40, 240):
            pygame.draw.polygon(far, (*pal["brick"], 165),
                                [(x, 420), (x + 110, 255), (x + 250, 420)])
            pygame.draw.polygon(far, (*pal["brick_dark"], 175),
                                [(x + 90, 420), (x + 190, 290), (x + 310, 420)])

    elif name == "throne":
        for x in range(36, width, 192):
            pygame.draw.rect(far, (*pal["brick"], 190), (x, 90, 48, 330))
            pygame.draw.rect(far, (*pal["accent"], 100), (x + 4, 90, 6, 330))
            pygame.draw.polygon(far, (*pal["brick_hi"], 175),
                                [(x + 64, 120), (x + 144, 120), (x + 104, 240)])

    elif name == "palace":
        for x in range(48, width, 192):
            pygame.draw.rect(far, (*pal["brick"], 175), (x, 200, 96, 210))
            for px in range(x + 10, x + 86, 22):
                pygame.draw.rect(far, (*pal["brick_hi"], 170), (px, 215, 8, 195))
            pygame.draw.ellipse(far, (*pal["brick"], 185), (x + 12, 145, 72, 75))
            # Tiny gold finial
            pygame.draw.polygon(far, (*pal["accent"], 140),
                                [(x + 48, 125), (x + 42, 148), (x + 54, 148)])

    elif name == "shadow":
        # Gothic cathedral silhouettes: spires, arches, gargoyles
        for x in range(20, width, 200):
            # Main tower
            pygame.draw.rect(far, (*pal["brick"], 190), (x, 100, 56, 320))
            pygame.draw.polygon(far, (*pal["brick_hi"], 175),
                                [(x - 8, 100), (x + 28, 60), (x + 64, 100)])
            # Gargoyle perch
            pygame.draw.ellipse(far, (*pal["brick_dark"], 200), (x + 8, 180, 40, 30))
            # Flying buttresses
            pygame.draw.arc(far, (*pal["brick_hi"], 180),
                            (x - 40, 220, 120, 120), math.pi, 2 * math.pi, 8)
            # Stained glass window glow
            pygame.draw.ellipse(far, (*pal["accent"], 60), (x + 12, 130, 32, 50))

    elif name == "bone":
        # Bone wasteland: giant ribs, skulls, spinal columns
        for x in range(-60, width + 60, 280):
            # Giant rib cage arch
            pygame.draw.arc(far, (*pal["brick"], 180),
                            (x, 200, 200, 240), 0, math.pi, 12)
            pygame.draw.arc(far, (*pal["brick_dark"], 190),
                            (x + 20, 220, 160, 200), 0, math.pi, 8)
            # Vertebrae column
            for v in range(4):
                vy = 260 + v * 45
                pygame.draw.ellipse(far, (*pal["brick_hi"], 170), (x + 90, vy, 20, 28))
            # Skull
            pygame.draw.ellipse(far, (*pal["brick"], 195), (x + 70, 140, 60, 55))
            pygame.draw.ellipse(far, (*pal["brick_dark"], 200), (x + 80, 155, 18, 18))
            pygame.draw.ellipse(far, (*pal["brick_dark"], 200), (x + 102, 155, 18, 18))

    elif name == "void":
        # Void: floating geometric monoliths, cosmic rifts
        for x in range(40, width, 220):
            # Monolith
            pygame.draw.rect(far, (*pal["brick"], 200), (x, 160, 32, 260))
            pygame.draw.rect(far, (*pal["brick_hi"], 100), (x + 4, 160, 8, 260))
            # Floating shards
            for s in range(5):
                sx = x + 16 + math.sin(s * 2.1) * 120
                sy = 180 + s * 55 + math.cos(s * 1.7) * 30
                pts = [(sx, sy - 15), (sx + 18, sy), (sx, sy + 15), (sx - 18, sy)]
                pygame.draw.polygon(far, (*pal["accent"], 80), pts)
            # Rift ring
            pygame.draw.circle(far, (*pal["glow"], 50), (x + 16, 100), 60, 3)

    return far


def _build_glow(color, radius=70):
    """Single radial glow sprite cached once; reused every draw_lantern call."""
    size = radius * 2
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    surf.fill((0, 0, 0, 0))
    for r in range(radius, 0, -2):
        ratio = r / radius
        # Quadratic falloff: bright at centre, transparent at edge
        a = int(32 * (1.0 - ratio) ** 1.6)
        if a > 0:
            pygame.draw.circle(surf, (*color, a), (radius, radius), r)
    return surf


def _build_vignette(width, height, strength=175, inner_clear=0.50):
    """
    Radial darkening mask built once per screen size.
    Blitting a cached SRCALPHA surface each frame costs < 0.1 ms.
    """
    surf = pygame.Surface((width, height), pygame.SRCALPHA)
    surf.fill((0, 0, 0, 0))
    cx, cy = width * 0.5, height * 0.5
    max_dist = math.hypot(cx, cy)
    if max_dist <= 0:
        return surf
    step = 4
    for y in range(0, height, step):
        dy = (y + step * 0.5) - cy
        for x in range(0, width, step):
            dx = (x + step * 0.5) - cx
            norm_d = math.hypot(dx, dy) / max_dist
            if norm_d > inner_clear:
                span = max(0.001, 1.0 - inner_clear)
                edge_t = min(1.0, (norm_d - inner_clear) / span)
                alpha = int(strength * (edge_t ** 2.2))
                if alpha > 0:
                    pygame.draw.rect(surf, (0, 0, 0, alpha), (x, y, step, step))
    return surf


# ---------------------------------------------------------------------------
# Cache build
# ---------------------------------------------------------------------------

BGS  = {}   # name -> sky+masonry surface
FARS = {}   # name -> far parallax silhouette surface
_GLOWS = {} # name -> radial glow sprite for that theme's accent colour

VIGNETTE = None  # set by _build_all()


def _build_all(width, height):
    global VIGNETTE
    BGS.clear()
    FARS.clear()
    _GLOWS.clear()

    for name, pal in THEMES.items():
        BGS[name]   = _build_sky(name, pal, width, height)
        FARS[name]  = _build_far(name, pal, width, height)
        _GLOWS[name] = _build_glow(pal["glow"], radius=70)

    VIGNETTE = _build_vignette(width, height)


# Build immediately using the dimensions from config (W, H are already set).
_build_all(W, H)

# ---------------------------------------------------------------------------
# GLOW — backward-compatible export used by drawing.py's draw_lantern()
# The single pre-built sprite for the *current* theme is returned dynamically
# via get_glow(); the module-level GLOW alias defaults to the desert palette
# so existing code that imports GLOW directly still works.
# ---------------------------------------------------------------------------
GLOW = _GLOWS.get("desert") or _build_glow((240, 190, 90), radius=70)


def get_glow(theme_name: str):
    """Return the cached glow sprite for the given theme."""
    return _GLOWS.get(theme_name, GLOW)


def get_theme(name: str):
    """Return the palette dict for *name*, defaulting to 'desert'."""
    return THEMES.get(name, THEMES["desert"])


def init_theme_cache(width: int, height: int):
    """
    Call once after pygame.display.set_mode() or on window resize.
    Regenerates all cached surfaces at the new resolution.
    """
    global GLOW
    _build_all(width, height)
    GLOW = _GLOWS.get("desert", _build_glow((240, 190, 90), radius=70))
