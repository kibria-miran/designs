import math
import random
import struct
import sys

import pygame

W, H = 960, 540
GROUND = 460
FPS = 60

try:
    pygame.mixer.pre_init(22050, -16, 1, 512)
except pygame.error:
    pass
pygame.init()
screen = pygame.display.set_mode((W, H))
pygame.display.set_caption("Aladdin: Tactics of the Desert")
clock = pygame.time.Clock()
font = pygame.font.SysFont("georgia", 24, bold=True)
small = pygame.font.SysFont("georgia", 15)
big = pygame.font.SysFont("georgia", 52, bold=True)
huge = pygame.font.SysFont("georgia", 88, bold=True)

GOLD = (240, 200, 100)
RED = (200, 40, 40)
GREEN = (80, 220, 120)
BLUE = (80, 160, 255)
WHITE = (240, 240, 240)

# ---------------- sound ----------------
SOUNDS = {}

def make_sound(f0, f1, ms, vol=0.3):
    rate = 22050
    n = int(rate * ms / 1000)
    data, phase = [], 0.0
    for i in range(n):
        f = f0 + (f1 - f0) * i / n
        phase += 2 * math.pi * f / rate
        data.append(int(32767 * vol * (1 - i / n) * math.sin(phase)))
    return pygame.mixer.Sound(buffer=struct.pack("<%dh" % n, *data))

try:
    SOUNDS = {
        "jump": make_sound(300, 600, 120),
        "sword": make_sound(900, 300, 100),
        "throw": make_sound(500, 700, 80),
        "gem": make_sound(900, 1400, 120),
        "hurt": make_sound(300, 80, 300, 0.4),
        "hit": make_sound(200, 100, 120, 0.4),
        "win": make_sound(500, 1200, 600),
        "roll": make_sound(150, 400, 80),
        "stealth": make_sound(600, 200, 200),
        "fireball": make_sound(400, 200, 150),
        "select": make_sound(600, 900, 60),
    }
except Exception:
    SOUNDS = {}

def play(name):
    if name in SOUNDS:
        SOUNDS[name].play()


# ---------------- level themes ----------------
THEMES = {
    "dungeon": {
        "name": "Dungeon Depths",
        "top": (20, 18, 70), "bottom": (70, 50, 140),
        "brick": (40, 30, 110), "brick_dark": (20, 14, 60),
        "ground": (55, 35, 25), "ground_top": (90, 60, 40),
        "platform": (140, 100, 60), "platform_dark": (100, 70, 40),
        "accent": (110, 190, 100),
    },
    "lava": {
        "name": "Lava Escape",
        "top": (140, 20, 10), "bottom": (220, 60, 20),
        "brick": (100, 10, 5), "brick_dark": (60, 5, 2),
        "ground": (80, 15, 5), "ground_top": (255, 200, 50),
        "platform": (80, 60, 60), "platform_dark": (40, 20, 20),
        "accent": (200, 50, 30),
    },
    "palace": {
        "name": "Palace Rooftops",
        "top": (20, 30, 80), "bottom": (80, 120, 200),
        "brick": (60, 90, 160), "brick_dark": (30, 40, 90),
        "ground": (200, 180, 140), "ground_top": (240, 220, 160),
        "platform": (220, 200, 150), "platform_dark": (150, 120, 80),
        "accent": (255, 220, 100),
    },
}


def make_bg(theme):
    th = THEMES[theme]
    bg = pygame.Surface((W, H))
    for y in range(H):
        t = y / H
        r = int(th["top"][0] + (th["bottom"][0] - th["top"][0]) * t)
        g = int(th["top"][1] + (th["bottom"][1] - th["top"][1]) * t)
        b = int(th["top"][2] + (th["bottom"][2] - th["top"][2]) * t)
        pygame.draw.line(bg, (r, g, b), (0, y), (W, y))
    bw, bh = 64, 28
    bc = th["brick"]
    bd = th["brick_dark"]
    for row in range(H // bh + 2):
        offset = (row * bw // 2) % bw
        for col in range(-1, W // bw + 2):
            x, y = col * bw + offset, row * bh
            s = random.randint(-10, 10)
            c = (max(0, bc[0] + s), max(0, bc[1] + s), max(0, bc[2] + s))
            pygame.draw.rect(bg, c, (x, y, bw - 3, bh - 3))
            pygame.draw.line(bg, bd, (x, y + bh - 3), (x + bw - 3, y + bh - 3))
            pygame.draw.line(bg, bd, (x + bw - 3, y), (x + bw - 3, y + bh - 3))
    return bg


def make_glow():
    g = pygame.Surface((80, 80), pygame.SRCALPHA)
    for r in range(40, 0, -4):
        pygame.draw.circle(g, (255, 180, 60, int(20 * (1 - r / 40))), (40, 40), r)
    return g


BGS = {k: make_bg(k) for k in THEMES}
GLOW = make_glow()


# ---------------- level builder ----------------
def build_level(level_idx):
    random.seed(7 + level_idx * 13)
    WORLD = 4500 + level_idx * 800
    platforms, gems, apples, enemies = [], [], [], []
    level_cfg = [
        {"guards": 1.0, "bats": 0.0, "mages": 0.0, "gap": 450},
        {"guards": 1.0, "bats": 0.7, "mages": 0.3, "gap": 400},
        {"guards": 1.0, "bats": 0.8, "mages": 0.6, "gap": 350},
    ][level_idx]

    x = 450
    while x < WORLD - 900:
        w = random.randint(120, 240)
        y = GROUND - random.choice([90, 140, 190])
        platforms.append(pygame.Rect(x, y, w, 16))
        gems.append(pygame.Rect(x + w // 2 - 10, y - 36, 20, 20))
        x += w + random.randint(140, 300)

    for gx in range(300, WORLD - 800, 200):
        r = random.random()
        if r < 0.55:
            gems.append(pygame.Rect(gx, GROUND - 34, 20, 20))
        elif r < 0.8:
            apples.append(pygame.Rect(gx, GROUND - 30, 20, 20))

    # Enemy spawn
    for ex in range(700, WORLD - 700, 380):
        roll = random.random()
        if roll < level_cfg["mages"]:
            enemies.append({
                "type": "mage",
                "r": pygame.Rect(ex, GROUND - 48, 34, 48),
                "hp": 3, "max_hp": 3,
                "d": 1, "lo": ex - 60, "hi": ex + 60,
                "phase": random.random() * 6,
                "cooldown": 60, "telegraph": 0, "fireballs": [],
            })
        elif roll < level_cfg["mages"] + level_cfg["bats"]:
            enemies.append({
                "type": "bat",
                "r": pygame.Rect(ex, GROUND - 160, 30, 26),
                "hp": 1, "max_hp": 1,
                "d": 1, "lo": ex - 200, "hi": ex + 200,
                "phase": random.random() * 6,
                "base_y": GROUND - 160,
            })
        else:
            enemies.append({
                "type": "guard",
                "r": pygame.Rect(ex, GROUND - 48, 34, 48),
                "hp": 2, "max_hp": 2,
                "d": 1, "lo": ex - 120, "hi": ex + 120,
                "phase": random.random() * 6,
                "telegraph": 0, "strike_cd": 0,
            })
    return platforms, gems, apples, enemies, WORLD


def reset(level_idx=0, state="title"):
    platforms, gems, apples, enemies, world = build_level(level_idx)
    return {
        "p": pygame.Rect(80, GROUND - 52, 28, 52), "vy": 0.0, "face": 1, "anim": 0,
        "lives": 3, "score": 0, "apples": 5, "sword": 0, "inv": 0, "shots": [],
        "platforms": platforms, "gems": gems, "apples_map": apples, "enemies": enemies,
        "state": state, "tick": 0, "shake": 0, "scarf": [],
        "world": world, "level": level_idx,
        "combo": 0, "combo_timer": 0, "best_combo": 0,
        "roll_cd": 0, "roll_t": 0, "stealth": 0,
        "fireballs": [],
        "level_complete": False,
    }


# ---------------- drawing ----------------
def draw_chain(x, y0, y1, t, offset=0):
    for i in range(int(y0), int(y1), 12):
        xx = x + math.sin(t * 0.02 + i * 0.05 + offset) * 2
        pygame.draw.ellipse(screen, (30, 30, 60), (xx - 5, i, 10, 12))
        pygame.draw.ellipse(screen, (90, 90, 130), (xx - 5, i, 10, 12), 2)


def draw_lantern(x, y, t, th):
    screen.blit(GLOW, (x - 40, y - 40))
    cx = x + math.sin(t * 0.03) * 4
    pygame.draw.line(screen, (60, 40, 20), (x, y - 40), (cx, y - 14), 2)
    pygame.draw.polygon(screen, (200, 130, 40),
                        [(cx - 10, y - 14), (cx + 10, y - 14), (cx + 6, y + 12), (cx - 6, y + 12)])
    pygame.draw.rect(screen, (255, 220, 120), (cx - 6, y - 12, 12, 22))
    pygame.draw.rect(screen, (120, 70, 20), (cx - 12, y - 16, 24, 4))


def draw_gem(r, cam, t):
    cx = r.centerx - cam
    cy = r.centery + math.sin(t * 0.1 + r.x) * 2
    pts = [(cx, cy - 11), (cx + 10, cy), (cx, cy + 11), (cx - 10, cy)]
    pygame.draw.polygon(screen, (100, 230, 255), pts)
    pygame.draw.polygon(screen, (30, 130, 180), pts, 2)
    pygame.draw.line(screen, (255, 255, 255), (cx - 2, cy - 6), (cx + 2, cy - 2), 2)


def draw_apple(r, cam):
    cx, cy = r.centerx - cam, r.centery
    pygame.draw.circle(screen, (200, 40, 40), (cx, cy), 10)
    pygame.draw.circle(screen, (240, 90, 90), (cx - 3, cy - 3), 4)
    pygame.draw.line(screen, (60, 140, 40), (cx, cy - 9), (cx + 5, cy - 14), 3)


def draw_guard(en, cam, t):
    r = en["r"]
    x, y = r.x - cam, r.y
    walk = math.sin(t * 0.15 + en["phase"]) * 2
    # telegraph flash
    if en["telegraph"] > 0:
        pygame.draw.rect(screen, (255, 60, 60), r.move(-cam, 0), 3)
    pygame.draw.rect(screen, (40, 45, 70), (x + 6, y + 32 + walk, 8, 16))
    pygame.draw.rect(screen, (40, 45, 70), (x + 20, y + 32 - walk, 8, 16))
    pygame.draw.rect(screen, (90, 100, 130), (x + 4, y + 14, 26, 22))
    pygame.draw.rect(screen, (200, 170, 60), (x + 10, y + 20, 14, 6))
    pygame.draw.circle(screen, (220, 170, 120), (x + 17, y + 10), 9)
    pygame.draw.rect(screen, (120, 130, 160), (x + 7, y, 20, 8))
    pygame.draw.rect(screen, (200, 60, 60), (x + 15, y - 6, 4, 8))
    pygame.draw.rect(screen, (30, 30, 30), (x + 12, y + 9, 3, 3))
    pygame.draw.rect(screen, (30, 30, 30), (x + 20, y + 9, 3, 3))
    # health pips
    for i in range(en["max_hp"]):
        c = (240, 60, 60) if i < en["hp"] else (60, 20, 20)
        pygame.draw.rect(screen, c, (x + 6 + i * 10, y - 12, 6, 3))
    if en["d"] > 0:
        pygame.draw.line(screen, (150, 110, 70), (x + 30, y + 40), (x + 40, y - 6), 3)
        pygame.draw.polygon(screen, (220, 220, 240), [(x + 36, y - 6), (x + 44, y - 6), (x + 40, y - 18)])
    else:
        pygame.draw.line(screen, (150, 110, 70), (x + 4, y + 40), (x - 6, y - 6), 3)
        pygame.draw.polygon(screen, (220, 220, 240), [(x - 10, y - 6), (x - 2, y - 6), (x - 6, y - 18)])


def draw_bat(en, cam, t):
    r = en["r"]
    x, y = r.x - cam, r.y
    flap = math.sin(t * 0.3 + en["phase"]) * 6
    pygame.draw.ellipse(screen, (60, 30, 80), (x + 8, y + 4, 14, 18))  # body
    # wings
    pygame.draw.polygon(screen, (100, 60, 130), [
        (x + 12, y + 8), (x - 10, y - 4 + flap), (x - 14, y + 8), (x + 4, y + 12)])
    pygame.draw.polygon(screen, (100, 60, 130), [
        (x + 18, y + 8), (x + 40, y - 4 + flap), (x + 44, y + 8), (x + 26, y + 12)])
    # eyes
    pygame.draw.circle(screen, (255, 60, 60), (x + 12, y + 10), 2)
    pygame.draw.circle(screen, (255, 60, 60), (x + 18, y + 10), 2)
    # hp pips
    for i in range(en["max_hp"]):
        c = (240, 60, 60) if i < en["hp"] else (60, 20, 20)
        pygame.draw.rect(screen, c, (x + 9 + i * 8, y - 8, 5, 3))


def draw_mage(en, cam, t):
    r = en["r"]
    x, y = r.x - cam, r.y
    pygame.draw.rect(screen, (60, 30, 90), (x + 4, y + 20, 26, 30))
    pygame.draw.circle(screen, (220, 170, 120), (x + 17, y + 12), 10)
    # hat
    pygame.draw.polygon(screen, (80, 40, 130), [
        (x + 2, y + 4), (x + 17, y - 20), (x + 32, y + 4)])
    pygame.draw.rect(screen, (120, 60, 180), (x + 2, y + 2, 30, 4))
    # staff
    pygame.draw.line(screen, (150, 100, 50), (x + 30, y + 48), (x + 36, y - 10), 3)
    orb_c = (255, 200, 60) if en["telegraph"] > 0 else (120, 80, 200)
    pygame.draw.circle(screen, orb_c, (x + 36, y - 12), 6)
    if en["telegraph"] > 0:
        glow = pygame.Surface((40, 40), pygame.SRCALPHA)
        for rr in range(20, 0, -3):
            pygame.draw.circle(glow, (255, 120, 60, int(30 * (1 - rr / 20))), (20, 20), rr)
        screen.blit(glow, (x + 16, y - 32))
    for i in range(en["max_hp"]):
        c = (240, 60, 60) if i < en["hp"] else (60, 20, 20)
        pygame.draw.rect(screen, c, (x + 6 + i * 10, y - 16, 6, 3))


def draw_fireball(fb, cam, t):
    x = int(fb["x"] - cam)
    y = int(fb["y"])
    glow = pygame.Surface((30, 30), pygame.SRCALPHA)
    for rr in range(15, 0, -3):
        pygame.draw.circle(glow, (255, 140, 40, int(40 * (1 - rr / 15))), (15, 15), rr)
    screen.blit(glow, (x - 15, y - 15))
    pygame.draw.circle(screen, (255, 120, 40), (x, y), 6)
    pygame.draw.circle(screen, (255, 240, 120), (x, y), 3)


def draw_hero(g, cam):
    p, face = g["p"], g["face"]
    if g["inv"] > 0 and (g["inv"] // 5) % 2:
        return
    x, y = p.x - cam, p.y

    # stealth aura
    if g["stealth"] > 0:
        aura = pygame.Surface((60, 80), pygame.SRCALPHA)
        for rr in range(30, 0, -3):
            pygame.draw.circle(aura, (80, 200, 255, 15), (30, 40), rr)
        screen.blit(aura, (x - 16, y - 10))

    # rolling
    if g["roll_t"] > 0:
        pygame.draw.circle(screen, (40, 150, 150), (x + 14, y + 26), 22)
        pygame.draw.arc(screen, (230, 200, 100), (x, y + 10, 28, 28), 0, math.pi, 3)
        return

    swing = int(math.sin(g["anim"] * 0.35) * 7) if g["vy"] == 0 else 0
    pygame.draw.rect(screen, (235, 235, 230), (x + 3 + swing, y + 36, 10, 16))
    pygame.draw.rect(screen, (215, 215, 210), (x + 15 - swing, y + 36, 10, 16))
    pygame.draw.rect(screen, (40, 150, 150), (x + 4, y + 20, 22, 18))
    pygame.draw.rect(screen, (230, 200, 100), (x + 10, y + 26, 10, 6))
    for i, s in enumerate(g["scarf"]):
        if i > 0:
            pygame.draw.line(screen, (230, 140, 40), (s[0] - cam, s[1]),
                             (g["scarf"][i - 1][0] - cam, g["scarf"][i - 1][1]), max(1, 5 - i))
    pygame.draw.circle(screen, (225, 170, 120), (x + 14, y + 12), 9)
    pygame.draw.rect(screen, (40, 30, 30), (x + 5, y + 1, 18, 6))
    pygame.draw.rect(screen, (60, 190, 90), (x + 5, y + 6, 18, 3))
    pygame.draw.rect(screen, (30, 30, 30), (x + (18 if face > 0 else 8), y + 11, 3, 3))
    if g["sword"] > 0:
        sx = x + (28 if face > 0 else 0)
        pygame.draw.line(screen, (230, 230, 240), (sx, y + 26), (sx + 40 * face, y + 8), 5)
        pygame.draw.line(screen, (150, 150, 170), (sx, y + 26), (sx + 8 * face, y + 24), 4)


def draw_platform(r, cam, th):
    rr = r.move(-cam, 0)
    pygame.draw.rect(screen, th["platform"], rr)
    pygame.draw.rect(screen, th["platform_dark"], rr, 2)
    for bx in range(rr.x, rr.x + rr.w, 24):
        pygame.draw.line(screen, th["platform_dark"], (bx, rr.y + 4), (bx, rr.y + rr.h - 4), 1)
    pygame.draw.rect(screen, th["accent"], (rr.x, rr.y, rr.w, 4))


def draw_hud(g):
    panel = pygame.Surface((360, 100), pygame.SRCALPHA)
    panel.fill((10, 10, 40, 170))
    screen.blit(panel, (10, 10))
    for i in range(g["lives"]):
        pygame.draw.circle(screen, (220, 50, 60), (30 + i * 26, 30), 9)
        pygame.draw.circle(screen, (255, 130, 130), (27 + i * 26, 27), 3)
    pygame.draw.circle(screen, (200, 40, 40), (30, 66), 9)
    screen.blit(font.render(f"x{g['apples']}", True, GOLD), (44, 52))
    screen.blit(font.render(f"{g['score']:06d}", True, GOLD), (140, 52))

    # combo
    if g["combo_timer"] > 0:
        cx = W - 200
        screen.blit(font.render(f"COMBO x{g['combo']}", True, (255, 180, 60)), (cx, 20))
        bar = pygame.Rect(cx, 56, 150, 6)
        pygame.draw.rect(screen, (60, 40, 10), bar)
        pygame.draw.rect(screen, (255, 200, 60), (bar.x, bar.y, int(bar.w * g["combo_timer"] / 120), bar.h))

    # cooldown indicators
    roll_ready = g["roll_cd"] <= 0
    screen.blit(small.render("I ROLL", True, GREEN if roll_ready else (100, 100, 100)), (W - 200, 76))
    st_ready = g["stealth"] <= 0
    screen.blit(small.render("S STEALTH", True, BLUE if st_ready else (100, 100, 100)), (W - 120, 76))

    hint = small.render("A/D move  W jump  J sword  K apple  I roll  S stealth  Q quit", True, (180, 180, 200))
    screen.blit(hint, (10, H - 24))


def center(text, f, color, y, surf=None):
    if surf is None:
        surf = screen
    t = f.render(text, True, color)
    surf.blit(t, t.get_rect(center=(W // 2, y)))


def draw_world(g):
    t, p = g["tick"], g["p"]
    th = THEMES[["dungeon", "lava", "palace"][g["level"]]]
    cam = max(0, min(p.x - W // 3, g["world"] - W))
    if g["shake"] > 0:
        cam += random.randint(-4, 4)
        g["shake"] -= 1

    off = int(cam * 0.15) % W
    bg = BGS[["dungeon", "lava", "palace"][g["level"]]]
    screen.blit(bg, (-off, 0))
    screen.blit(bg, (W - off, 0))

    for cx in range(-1, 9):
        bx = cx * 220 - int(cam * 0.4) % 220
        draw_chain(bx, 0, 300, t, cx)
        draw_chain(bx + 100, 200, GROUND, t, cx + 3)
    for cx in range(-1, 8):
        draw_lantern(cx * 300 - int(cam * 0.35) % 300 + 120, 80, t, th)

    pygame.draw.rect(screen, th["ground"], (0, GROUND, W, H - GROUND))
    pygame.draw.rect(screen, th["ground_top"], (0, GROUND, W, 10))
    shift = int(cam) % 60
    for bx in range(0, W + 60, 60):
        pygame.draw.line(screen, th["brick_dark"], (bx - shift, GROUND + 10), (bx - shift, H), 2)

    # exit portal
    portal_x = g["world"] - 100
    if p.x > g["world"] - W:
        px = portal_x - cam
        glow = pygame.Surface((80, 160), pygame.SRCALPHA)
        for rr in range(60, 0, -5):
            pygame.draw.circle(glow, (120, 240, 180, 25), (40, 80), rr)
        screen.blit(glow, (px - 40, GROUND - 160))
        pygame.draw.rect(screen, (60, 200, 120), (px - 20, GROUND - 140, 40, 140), 3)
        pygame.draw.rect(screen, (140, 255, 200), (px - 15, GROUND - 135, 30, 135))

    for pl in g["platforms"]:
        draw_platform(pl, cam, th)
    for gm in g["gems"]:
        draw_gem(gm, cam, t)
    for ap in g["apples_map"]:
        draw_apple(ap, cam)
    for en in g["enemies"]:
        if en["type"] == "guard":
            draw_guard(en, cam, t)
        elif en["type"] == "bat":
            draw_bat(en, cam, t)
        elif en["type"] == "mage":
            draw_mage(en, cam, t)
    for fb in g["fireballs"]:
        draw_fireball(fb, cam, t)
    for sh in g["shots"]:
        sx = int(sh[0] - cam)
        pygame.draw.circle(screen, (200, 40, 40), (sx, int(sh[1])), 7)
        pygame.draw.circle(screen, (240, 90, 90), (sx - 2, int(sh[1]) - 2), 3)
    draw_hero(g, cam)
    draw_hud(g)


def draw_menu(g):
    t = g["tick"]
    screen.fill((20, 15, 45))
    # animated background
    for i in range(30):
        x = (i * 60 + t) % W
        y = (i * 37 + t * 2) % H
        pygame.draw.circle(screen, (40 + i % 30, 30, 80), (x, y), 2)
    center("ALADDIN", huge, GOLD, 120)
    center("TACTICS OF THE DESERT", font, WHITE, 190)

    options = ["PLAY", "LEVEL SELECT", "QUIT"]
    for i, opt in enumerate(options):
        col = GOLD if i == g["menu_idx"] else (200, 200, 200)
        y = 290 + i * 60
        if i == g["menu_idx"]:
            pygame.draw.rect(screen, (60, 40, 100), (W // 2 - 160, y - 25, 320, 44))
        center(opt, font, col, y)
    center("Enter / Space to select", small, (180, 180, 200), H - 60)


def draw_level_select(g):
    screen.fill((20, 15, 45))
    center("SELECT LEVEL", big, GOLD, 100)
    for i, (key, th) in enumerate(THEMES.items()):
        y = 200 + i * 100
        col = GOLD if i == g["menu_idx"] else (200, 200, 200)
        pygame.draw.rect(screen, th["brick"], (W // 2 - 200, y - 30, 400, 70))
        pygame.draw.rect(screen, th["platform"], (W // 2 - 200, y - 30, 400, 70), 2)
        center(th["name"], font, col, y - 5)
        center(f"Level {i + 1}", small, (200, 200, 200), y + 20)
    center("Enter to start  /  Esc to back", small, (180, 180, 200), H - 40)


def draw(g):
    if g["state"] == "title":
        draw_menu(g)
        return
    if g["state"] == "level_select":
        draw_level_select(g)
        return

    draw_world(g)

    if g["state"] != "play":
        overlay = pygame.Surface((W, H), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 150))
        screen.blit(overlay, (0, 0))
        win = g["state"] == "win"
        center("LEVEL COMPLETE!" if win else "GAME OVER", huge, GOLD if win else (255, 80, 80), H // 2 - 40)
        center(f"Score {g['score']}  Best Combo x{g['best_combo']}", font, WHITE, H // 2 + 30)
        if win:
            center("Press N for next level, R to restart", small, (200, 200, 200), H // 2 + 70)
        else:
            center("Press R to retry", small, (200, 200, 200), H // 2 + 70)


# ---------------- logic ----------------
def on_floor(g):
    p = g["p"]
    if p.bottom >= GROUND:
        return True
    return any(pl.top == p.bottom and p.right > pl.left and p.left < pl.right for pl in g["platforms"])


def hurt_player(g):
    g["lives"] -= 1
    g["inv"] = 90
    g["shake"] = 10
    g["p"].x = max(0, g["p"].x - 120)
    g["vy"] = -8
    g["combo"] = 0
    g["combo_timer"] = 0
    play("hurt")


def add_combo(g):
    g["combo"] += 1
    g["combo_timer"] = 120
    g["best_combo"] = max(g["best_combo"], g["combo"])


def kill_enemy(g, en):
    mult = 1 + g["combo"] // 3
    if en["type"] == "guard":
        g["score"] += 100 * mult
    elif en["type"] == "bat":
        g["score"] += 75 * mult
    elif en["type"] == "mage":
        g["score"] += 200 * mult
    add_combo(g)
    g["enemies"].remove(en)


def update(g):
    g["tick"] += 1
    p = g["p"]
    keys = pygame.key.get_pressed()

    if g["combo_timer"] > 0:
        g["combo_timer"] -= 1
    if g["inv"] > 0:
        g["inv"] -= 1
    if g["roll_cd"] > 0:
        g["roll_cd"] -= 1
    if g["stealth"] > 0:
        g["stealth"] -= 1

    # movement
    dx = 0
    if g["roll_t"] <= 0:
        dx = (keys[pygame.K_d] or keys[pygame.K_RIGHT]) - (keys[pygame.K_a] or keys[pygame.K_LEFT])
    if dx:
        g["face"] = dx
        if on_floor(g):
            g["anim"] += 1
    speed = 6
    if g["stealth"] > 0:
        speed = 4
    if g["roll_t"] > 0:
        p.x += g["face"] * 14
        g["roll_t"] -= 1
    else:
        p.x += dx * speed
    p.x = max(0, min(g["world"] - 60, p.x))

    if g["vy"] != 0 or dx:
        g["scarf"].insert(0, (p.x + 8, p.y + 26))
        if len(g["scarf"]) > 6:
            g["scarf"].pop()

    # gravity
    prev_bottom = p.bottom
    g["vy"] = min(g["vy"] + 0.8, 18)
    p.y += int(g["vy"])
    if g["vy"] >= 0:
        if p.bottom >= GROUND:
            p.bottom = GROUND
            g["vy"] = 0
        else:
            for pl in g["platforms"]:
                if prev_bottom <= pl.top <= p.bottom and p.right > pl.left and p.left < pl.right:
                    p.bottom = pl.top
                    g["vy"] = 0
                    break

    # sword
    if g["sword"] > 0:
        g["sword"] -= 1
        hit = pygame.Rect(p.right if g["face"] > 0 else p.left - 50, p.y, 50, p.height)
        for en in g["enemies"][:]:
            if hit.colliderect(en["r"]):
                en["hp"] -= 1
                g["shake"] = 6
                play("hit")
                if en["hp"] <= 0:
                    kill_enemy(g, en)

    # shots
    for sh in g["shots"][:]:
        sh[0] += 12 * sh[2]
        r = pygame.Rect(sh[0] - 6, sh[1] - 6, 12, 12)
        gone = sh[0] < 0 or sh[0] > g["world"]
        for en in g["enemies"][:]:
            if r.colliderect(en["r"]):
                en["hp"] -= 1
                gone = True
                if en["hp"] <= 0:
                    kill_enemy(g, en)
                break
        if gone:
            g["shots"].remove(sh)

    # fireballs
    for fb in g["fireballs"][:]:
        fb["x"] += fb["vx"]
        fb["y"] += fb["vy"]
        fb["vy"] += 0.2
        r = pygame.Rect(int(fb["x"]) - 6, int(fb["y"]) - 6, 12, 12)
        if r.colliderect(p) and g["inv"] == 0:
            hurt_player(g)
            g["fireballs"].remove(fb)
            continue
        if fb["y"] > GROUND or fb["x"] < 0 or fb["x"] > g["world"]:
            g["fireballs"].remove(fb)

    # enemies
    stealth_factor = 0.4 if g["stealth"] > 0 else 1.0
    for en in g["enemies"][:]:
        if en["type"] == "guard":
            if en["telegraph"] > 0:
                en["telegraph"] -= 1
            en["r"].x += int(2 * en["d"] * stealth_factor)
            if en["r"].x > en["hi"] or en["r"].x < en["lo"]:
                en["d"] *= -1
            if g["inv"] == 0 and p.colliderect(en["r"]):
                hurt_player(g)
            elif g["inv"] == 0 and g["stealth"] == 0:
                if abs(p.centerx - en["r"].centerx) < 80 and p.bottom >= GROUND - 5:
                    if en["strike_cd"] <= 0:
                        en["telegraph"] = 20
                        en["strike_cd"] = 90
                    else:
                        en["strike_cd"] -= 1

        elif en["type"] == "bat":
            en["r"].x += int(3 * en["d"] * stealth_factor)
            en["r"].y = en["base_y"] + int(math.sin(g["tick"] * 0.1 + en["phase"]) * 40)
            if en["r"].x > en["hi"] or en["r"].x < en["lo"]:
                en["d"] *= -1
            if g["inv"] == 0 and p.colliderect(en["r"]):
                hurt_player(g)

        elif en["type"] == "mage":
            en["r"].x += int(1 * en["d"] * stealth_factor)
            if en["r"].x > en["hi"] or en["r"].x < en["lo"]:
                en["d"] *= -1
            if g["telegraph"] > 0:
                en["telegraph"] -= 1
            en["cooldown"] -= 1
            if en["cooldown"] <= 0 and g["stealth"] == 0:
                if abs(p.centerx - en["r"].centerx) < 400:
                    en["telegraph"] = 30
                    en["cooldown"] = 120
            if en["telegraph"] == 1:
                dx_ = p.centerx - en["r"].centerx
                dy_ = p.centery - en["r"].centery
                dist = math.hypot(dx_, dy_) or 1
                g["fireballs"].append({
                    "x": en["r"].centerx,
                    "y": en["r"].centery,
                    "vx": dx_ / dist * 5,
                    "vy": dy_ / dist * 5,
                })
                play("fireball")

    # pickups
    for gm in g["gems"][:]:
        if p.colliderect(gm):
            g["gems"].remove(gm)
            g["score"] += 25
            play("gem")
    for ap in g["apples_map"][:]:
        if p.colliderect(ap):
            g["apples_map"].remove(ap)
            g["apples"] += 3
            play("gem")

    # win/lose
    if g["lives"] <= 0:
        g["state"] = "dead"
    elif p.x >= g["world"] - 100:
        g["score"] += g["lives"] * 300
        g["state"] = "win"
        play("win")


def main():
    state = "title"
    level_idx = 0
    g = reset(level_idx, state)
    g["menu_idx"] = 0
    menu_state = "title"

    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_q and g["state"] != "play":
                    pygame.quit()
                    sys.exit()

                # menu navigation
                if g["state"] == "title":
                    if e.key in (pygame.K_UP, pygame.K_w):
                        g["menu_idx"] = (g["menu_idx"] - 1) % 3
                        play("select")
                    elif e.key in (pygame.K_DOWN, pygame.K_s):
                        g["menu_idx"] = (g["menu_idx"] + 1) % 3
                        play("select")
                    elif e.key in (pygame.K_RETURN, pygame.K_SPACE):
                        if g["menu_idx"] == 0:
                            g = reset(0, "play")
                        elif g["menu_idx"] == 1:
                            g["state"] = "level_select"
                            g["menu_idx"] = 0
                        else:
                            pygame.quit()
                            sys.exit()
                    continue

                if g["state"] == "level_select":
                    if e.key in (pygame.K_UP, pygame.K_w):
                        g["menu_idx"] = (g["menu_idx"] - 1) % 3
                        play("select")
                    elif e.key in (pygame.K_DOWN, pygame.K_s):
                        g["menu_idx"] = (g["menu_idx"] + 1) % 3
                        play("select")
                    elif e.key in (pygame.K_RETURN, pygame.K_SPACE):
                        g = reset(g["menu_idx"], "play")
                    elif e.key == pygame.K_ESCAPE:
                        g["state"] = "title"
                        g["menu_idx"] = 0
                    continue

                if g["state"] == "play":
                    if e.key == pygame.K_ESCAPE:
                        g["state"] = "title"
                        g["menu_idx"] = 0
                        continue
                    if e.key in (pygame.K_w, pygame.K_UP, pygame.K_SPACE) and on_floor(g):
                        g["vy"] = -15
                        play("jump")
                    elif e.key == pygame.K_j:
                        g["sword"] = 10
                        play("sword")
                    elif e.key == pygame.K_k and g["apples"] > 0:
                        g["apples"] -= 1
                        g["shots"].append([g["p"].centerx, g["p"].y + 20, g["face"]])
                        play("throw")
                    elif e.key == pygame.K_i and g["roll_cd"] <= 0 and on_floor(g):
                        g["roll_t"] = 18
                        g["roll_cd"] = 60
                        g["inv"] = 15
                        play("roll")
                    elif e.key == pygame.K_s and g["stealth"] <= 0:
                        g["stealth"] = 180
                        play("stealth")
                    continue

                if g["state"] in ("win", "dead"):
                    if e.key == pygame.K_r:
                        g = reset(g["level"], "play")
                    elif e.key == pygame.K_n and g["state"] == "win":
                        if g["level"] + 1 < 3:
                            g = reset(g["level"] + 1, "play")
                        else:
                            g = reset(0, "play")
                    elif e.key == pygame.K_ESCAPE:
                        g["state"] = "title"
                        g["menu_idx"] = 0
                    continue

        if g["state"] == "play":
            update(g)
        else:
            g["tick"] += 1

        draw(g)
        pygame.display.flip()
        clock.tick(FPS)


if __name__ == "__main__":
    main()