"""Theme palettes, parallax layers, and lighting glow for Aladdin."""
import math
import random
import pygame
from config import W, H

THEMES = {
    "dungeon": {
        "sky_top": (14, 10, 42),
        "sky_bot": (48, 28, 96),
        "brick": (42, 28, 98),
        "brick_hi": (66, 46, 132),
        "brick_dark": (18, 12, 50),
        "ground": (54, 32, 26),
        "ground_top": (132, 88, 48),
        "platform": (118, 82, 50),
        "platform_dark": (46, 28, 28),
        "accent": (92, 176, 108),
        "glow": (255, 195, 80),
    },
    "lava": {
        "sky_top": (38, 8, 16),
        "sky_bot": (125, 28, 22),
        "brick": (78, 24, 36),
        "brick_hi": (115, 38, 44),
        "brick_dark": (28, 10, 18),
        "ground": (38, 20, 24),
        "ground_top": (210, 78, 28),
        "platform": (96, 78, 74),
        "platform_dark": (34, 24, 28),
        "accent": (255, 145, 45),
        "glow": (255, 110, 28),
    },
    "palace": {
        "sky_top": (12, 22, 64),
        "sky_bot": (54, 86, 156),
        "brick": (32, 46, 104),
        "brick_hi": (56, 76, 148),
        "brick_dark": (14, 22, 56),
        "ground": (64, 46, 52),
        "ground_top": (214, 172, 78),
        "platform": (150, 114, 68),
        "platform_dark": (58, 40, 38),
        "accent": (245, 204, 96),
        "glow": (255, 224, 130),
    },
}

BGS, FARS = {}, {}

GLOW = pygame.Surface((140, 140), pygame.SRCALPHA)
for radius in range(68, 0, -2):
    alpha = int(3 + 28 * (1 - radius / 68))
    pygame.draw.circle(GLOW, (255, 195, 95, alpha), (70, 70), radius)


def _lerp_col(c1, c2, t):
    """Linearly interpolate between two RGB colors."""
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t),
    )


for name, pal in THEMES.items():
    rng = random.Random(hash(name) & 0xFFFFFFFF)
    bg = pygame.Surface((W, H))

    # Vertical gradient sky/backdrop
    for y in range(H):
        pygame.draw.line(bg, _lerp_col(pal["sky_top"], pal["sky_bot"], y / H), (0, y), (W, y))

    # Staggered masonry courses with top highlight & mortar shadow
    bh, bw = 28, 64
    for row in range(H // bh + 2):
        y = row * bh
        offset = (row * (bw // 2)) % bw
        for col in range(-1, W // bw + 2):
            x = col * bw + offset
            shade = rng.randint(-6, 6)
            c = tuple(max(0, min(255, v + shade)) for v in pal["brick"])
            pygame.draw.rect(bg, c, (x, y, bw - 2, bh - 2), border_radius=2)
            pygame.draw.line(bg, pal["brick_hi"], (x + 1, y + 1), (x + bw - 4, y + 1), 1)
            pygame.draw.line(bg, pal["brick_dark"], (x, y + bh - 2), (x + bw - 2, y + bh - 2), 2)

    # Ambient stars / embers / desert sparkles
    for _ in range(45):
        sx = rng.randint(0, W - 1)
        sy = rng.randint(12, H - 110)
        sr = rng.choice([1, 1, 2])
        sc = (255, 235, 175) if name != "lava" else (255, 140, 60)
        pygame.draw.circle(bg, sc, (sx, sy), sr)

    # Mid-far architectural / volcanic silhouettes (tile seamlessly at W=960)
    far = pygame.Surface((W, H), pygame.SRCALPHA)
    if name == "dungeon":
        for x in range(24, W, 160):
            pygame.draw.rect(far, (14, 9, 44, 175), (x, 120, 56, 280))
            pygame.draw.rect(far, (28, 18, 72, 185), (x + 8, 120, 8, 280))
            pygame.draw.arc(far, (36, 24, 92, 200), (x - 16, 76, 88, 110), 0, math.pi, 6)
    elif name == "lava":
        for x in range(10, W, 120):
            pygame.draw.polygon(far, (32, 12, 22, 190), [(x, 420), (x + 42, 195), (x + 96, 420)])
            pygame.draw.polygon(far, (95, 32, 24, 140), [(x + 42, 195), (x + 56, 250), (x + 36, 260)])
    else:
        for x in range(48, W, 192):
            # Palace colonnade + onion dome silhouette
            pygame.draw.rect(far, (10, 18, 54, 175), (x, 200, 96, 210))
            for px in range(x + 10, x + 86, 22):
                pygame.draw.rect(far, (24, 38, 92, 170), (px, 215, 8, 195))
            pygame.draw.ellipse(far, (14, 24, 68, 185), (x + 12, 145, 72, 75))
            pygame.draw.polygon(far, (245, 204, 96, 150), [(x + 48, 125), (x + 42, 148), (x + 54, 148)])

    BGS[name] = bg
    FARS[name] = far
