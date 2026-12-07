"""
levels.py — Six-level campaign definitions for Desert Rogue: Endless Sands.
"""

import pygame
from config import GROUND


def R(x, y, w, h):
    return pygame.Rect(x, y, w, h)


LEVELS = [
    # ------------------------------------------------------------------
    # 1. DUNGEON DEPTHS — Teach: Sword + Charge Attack, Apples, Spikes
    # ------------------------------------------------------------------
    {
        "name": "Dungeon Depths",
        "theme": "dungeon",
        "world": 4000,
        "start": (80, GROUND - 52),
        "exit_x": 3860,
        "checkpoints": [1550, 2950],
        "ground_segments": [(0, 4000)],
        "music": "dungeon",
        "story": 'Cellmate: "The Seal is in the Vizier\'s pocket, not yours."',
        "teach": "J: Sword (hold = Charge)  K: Throw Apple  Space/W: Jump spikes",
        "platforms": [
            R(300, GROUND - 90, 160, 16),
            R(760, GROUND - 90, 160, 16),
            R(980, GROUND - 160, 150, 16),
            # Hidden upper gem room off main path
            R(1180, GROUND - 235, 160, 16),
            R(1400, GROUND - 90, 180, 16),
            R(1780, GROUND - 90, 160, 16),
            R(2020, GROUND - 155, 160, 16),
            R(2280, GROUND - 90, 180, 16),
            R(2560, GROUND - 150, 180, 16),
            R(2860, GROUND - 90, 180, 16),
        ],
        "hazards": [
            {"type": "spikes", "x": 580, "y": GROUND - 18, "w": 72, "h": 18},
            {"type": "spikes", "x": 1660, "y": GROUND - 18, "w": 84, "h": 18},
            {"type": "spikes", "x": 2480, "y": GROUND - 18, "w": 72, "h": 18},
        ],
        "moving": [],
        "vision_zones": [],
        "enemies": [
            # Teach zone
            {"type": "guard", "x": 950, "y": GROUND - 48, "lo": 820, "hi": 1150},
            # Test zone
            {"type": "guard", "x": 1880, "y": GROUND - 48, "lo": 1760, "hi": 2080},
            {"type": "guard", "x": 2100, "y": GROUND - 155 - 48, "lo": 2020, "hi": 2170},
            {"type": "guard", "x": 2650, "y": GROUND - 48, "lo": 2550, "hi": 2840},
            # Set-piece: 3 guards in a row, no gaps
            {"type": "guard", "x": 3200, "y": GROUND - 48, "lo": 3120, "hi": 3360},
            {"type": "guard", "x": 3380, "y": GROUND - 48, "lo": 3300, "hi": 3540},
            {"type": "guard", "x": 3560, "y": GROUND - 48, "lo": 3480, "hi": 3740},
        ],
        "gems": [
            (380, GROUND - 120),
            (840, GROUND - 120),
            # Hidden upper gem room
            (1220, GROUND - 265),
            (1260, GROUND - 265),
            (1300, GROUND - 265),
            (1860, GROUND - 120),
            (2100, GROUND - 185),
            (2640, GROUND - 180),
            (2940, GROUND - 120),
        ],
        "apples": [
            (460, GROUND - 30),
            (1480, GROUND - 120),
            (2360, GROUND - 120),
        ],
        # Hearts only before set-pieces
        "hearts": [(3010, GROUND - 36)],
    },

    # ------------------------------------------------------------------
    # 2. LAVA ESCAPE — Teach: Gap jumping, Dodge Roll; Set-piece: Collapsing + Bats
    # ------------------------------------------------------------------
    {
        "name": "Lava Escape",
        "theme": "lava",
        "world": 4800,
        "start": (80, GROUND - 52),
        "exit_x": 4660,
        "checkpoints": [1500, 3000, 3750],
        "lava": True,
        "music": "lava",
        "story": "Prison forge is burning; escape before it floods.",
        "teach": "Jump across lava gaps  I: Dodge Roll through fireballs!",
        "ground_segments": [
            (0, 440),
            (1120, 1420),
            (1850, 2180),
            (2800, 3080),
            (3600, 3900),
            (4550, 4800),
        ],
        "platforms": [
            R(500, GROUND - 90, 150, 16),
            R(740, GROUND - 150, 150, 16),
            R(960, GROUND - 90, 160, 16),
            # Hidden high gem alcove
            R(1220, GROUND - 150, 140, 16),
            R(1240, GROUND - 235, 140, 16),
            # Checkpoint 1500 safe platform
            R(1450, GROUND - 90, 180, 16),
            R(1700, GROUND - 140, 160, 16),
            R(1950, GROUND - 90, 160, 16),
            R(2220, GROUND - 145, 160, 16),
            R(2460, GROUND - 90, 160, 16),
            R(2700, GROUND - 165, 160, 16),
            R(2950, GROUND - 90, 170, 16),
            R(3200, GROUND - 150, 170, 16),
            R(3440, GROUND - 95, 160, 16),
            # Set-piece safe anchor platforms around collapsing span
            R(3700, GROUND - 90, 160, 16),
            R(4440, GROUND - 95, 150, 16),
        ],
        "hazards": [
            {"type": "spikes", "x": 1240, "y": GROUND - 18, "w": 64, "h": 18},
            {"type": "spikes", "x": 2020, "y": GROUND - 18, "w": 64, "h": 18},
            # Final set-piece: collapsing platforms over lava
            {"type": "collapse", "x": 3920, "y": GROUND - 105, "w": 130, "h": 16},
            {"type": "collapse", "x": 4100, "y": GROUND - 145, "w": 130, "h": 16},
            {"type": "collapse", "x": 4280, "y": GROUND - 110, "w": 130, "h": 16},
        ],
        "moving": [],
        "vision_zones": [],
        "enemies": [
            {"type": "bat", "x": 880, "y": GROUND - 170, "lo": 680, "hi": 1100},
            {"type": "guard", "x": 1520, "y": GROUND - 90 - 48, "lo": 1455, "hi": 1610},
            {"type": "bat", "x": 1950, "y": GROUND - 200, "lo": 1800, "hi": 2200},
            {"type": "mage", "x": 2860, "y": GROUND - 48, "lo": 2810, "hi": 3040},
            {"type": "bat", "x": 3240, "y": GROUND - 200, "lo": 3100, "hi": 3450},
            {"type": "guard", "x": 3660, "y": GROUND - 48, "lo": 3610, "hi": 3860},
            # Set-piece bats above collapsing platforms
            {"type": "bat", "x": 4020, "y": GROUND - 210, "lo": 3900, "hi": 4220},
            {"type": "bat", "x": 4300, "y": GROUND - 200, "lo": 4150, "hi": 4460},
        ],
        "gems": [
            (560, GROUND - 120),
            (800, GROUND - 180),
            (1030, GROUND - 120),
            # Hidden upper gems
            (1275, GROUND - 265),
            (1325, GROUND - 265),
            (1760, GROUND - 170),
            (2280, GROUND - 175),
            (2760, GROUND - 195),
            (3270, GROUND - 180),
            (3985, GROUND - 140),
            (4165, GROUND - 180),
        ],
        "apples": [
            (350, GROUND - 30),
            (1920, GROUND - 30),
            (3000, GROUND - 120),
        ],
        "hearts": [(3780, GROUND - 36)],
        "embers": [600, 900, 1300, 1700, 2100, 2600, 3000, 3400, 4050, 4350],
    },

    # ------------------------------------------------------------------
    # 3. BAZAAR BY NIGHT — Teach: Stealth (S), Vision Cones, Lantern Zones
    # ------------------------------------------------------------------
    {
        "name": "Bazaar by Night",
        "theme": "market",
        "world": 4600,
        "start": (80, GROUND - 52),
        "exit_x": 4460,
        "checkpoints": [1700, 3300],
        "ground_segments": [(0, 4600)],
        "music": "market",
        "stealth_level": True,
        "story": "Disguise as a merchant; find the informant.",
        "teach": "S: Stealth cloak! Avoid guard cones & bright lantern circles for bonus!",
        "platforms": [
            R(420, GROUND - 95, 180, 16),
            R(720, GROUND - 150, 180, 16),
            R(1180, GROUND - 95, 180, 16),
            # Hidden rooftop gem room
            R(1380, GROUND - 175, 160, 16),
            R(1560, GROUND - 250, 180, 16),
            R(1960, GROUND - 95, 200, 16),
            R(2320, GROUND - 155, 200, 16),
            R(2760, GROUND - 95, 200, 16),
            R(3520, GROUND - 100, 200, 16),
            R(3860, GROUND - 155, 200, 16),
            R(4180, GROUND - 100, 180, 16),
        ],
        "hazards": [],
        "moving": [],
        "vision_zones": [
            {"kind": "lantern", "x": 640, "y": GROUND - 90, "radius": 95},
            {"kind": "lantern", "x": 1120, "y": GROUND - 90, "radius": 95},
            {"kind": "lantern", "x": 2220, "y": GROUND - 90, "radius": 100},
            {"kind": "lantern", "x": 2700, "y": GROUND - 90, "radius": 100},
            {"kind": "lantern", "x": 3760, "y": GROUND - 90, "radius": 105},
            {"kind": "lantern", "x": 4140, "y": GROUND - 90, "radius": 100},
        ],
        "enemies": [
            {"type": "guard", "x": 860, "y": GROUND - 48, "lo": 780, "hi": 1060},
            {"type": "guard", "x": 1460, "y": GROUND - 48, "lo": 1340, "hi": 1640},
            {"type": "bat", "x": 2060, "y": GROUND - 180, "lo": 1920, "hi": 2220},
            {"type": "guard", "x": 2440, "y": GROUND - 48, "lo": 2300, "hi": 2620},
            {"type": "guard", "x": 2980, "y": GROUND - 48, "lo": 2840, "hi": 3180},
            # Set-piece bazaar square
            {"type": "guard", "x": 3620, "y": GROUND - 48, "lo": 3480, "hi": 3740},
            {"type": "guard", "x": 3960, "y": GROUND - 48, "lo": 3820, "hi": 4080},
            {"type": "guard", "x": 4260, "y": GROUND - 48, "lo": 4140, "hi": 4380},
        ],
        "gems": [
            (500, GROUND - 125),
            (800, GROUND - 180),
            # Hidden rooftop gem cache
            (1610, GROUND - 280),
            (1650, GROUND - 280),
            (1690, GROUND - 280),
            (2040, GROUND - 125),
            (2400, GROUND - 185),
            (2840, GROUND - 125),
            (3600, GROUND - 130),
            (3950, GROUND - 185),
        ],
        "apples": [
            (320, GROUND - 30),
            (1820, GROUND - 30),
            (3180, GROUND - 30),
        ],
        "hearts": [(3340, GROUND - 36)],
    },

    # ------------------------------------------------------------------
    # 4. DUNE CARAVAN — Teach: Moving Platforms + Archer; Set-piece: Sandstorm
    # ------------------------------------------------------------------
    {
        "name": "Dune Caravan",
        "theme": "desert",
        "world": 5000,
        "start": (80, GROUND - 52),
        "exit_x": 4860,
        "checkpoints": [1700, 3450],
        "ground_segments": [(0, 5000)],
        "music": "desert",
        "sandstorm": (3500, 5000),
        "story": "Intercept the Vizier's oil caravan; find proof.",
        "teach": "Ride moving caravan carts & dodge/parry Archers!",
        "platforms": [
            R(340, GROUND - 90, 160, 16),
            R(1180, GROUND - 110, 180, 16),
            # Hidden oasis cliff gem room
            R(1380, GROUND - 190, 150, 16),
            R(1540, GROUND - 260, 160, 16),
            R(1880, GROUND - 95, 180, 16),
            R(2760, GROUND - 120, 180, 16),
            R(3380, GROUND - 90, 180, 16),
            R(4180, GROUND - 125, 180, 16),
        ],
        "moving": [
            {"x": 540, "y": GROUND - 95, "w": 150, "h": 16, "dx": 180, "dy": 0, "speed": 1.8, "style": "cart"},
            {"x": 880, "y": GROUND - 135, "w": 150, "h": 16, "dx": 160, "dy": 0, "speed": 2.0, "style": "cart"},
            {"x": 2120, "y": GROUND - 110, "w": 150, "h": 16, "dx": 220, "dy": 0, "speed": 2.2, "style": "cart"},
            {"x": 2480, "y": GROUND - 155, "w": 150, "h": 16, "dx": 180, "dy": 0, "speed": 2.1, "style": "cart"},
            {"x": 3020, "y": GROUND - 110, "w": 160, "h": 16, "dx": 210, "dy": 0, "speed": 2.2, "style": "cart"},
            # Sandstorm caravan carts
            {"x": 3660, "y": GROUND - 105, "w": 150, "h": 16, "dx": 190, "dy": 0, "speed": 2.4, "style": "cart"},
            {"x": 4420, "y": GROUND - 115, "w": 160, "h": 16, "dx": 190, "dy": 0, "speed": 2.4, "style": "cart"},
        ],
        "hazards": [
            {"type": "spikes", "x": 620, "y": GROUND - 18, "w": 96, "h": 18},
            {"type": "spikes", "x": 2240, "y": GROUND - 18, "w": 108, "h": 18},
            {"type": "spikes", "x": 3740, "y": GROUND - 18, "w": 108, "h": 18},
            {"type": "spikes", "x": 4500, "y": GROUND - 18, "w": 108, "h": 18},
        ],
        "vision_zones": [],
        "enemies": [
            {"type": "archer", "x": 1240, "y": GROUND - 110 - 48, "lo": 1190, "hi": 1330},
            {"type": "guard", "x": 1950, "y": GROUND - 48, "lo": 1840, "hi": 2120},
            {"type": "archer", "x": 2820, "y": GROUND - 120 - 48, "lo": 2770, "hi": 2910},
            {"type": "bat", "x": 3120, "y": GROUND - 200, "lo": 2980, "hi": 3320},
            # Sandstorm set-piece
            {"type": "archer", "x": 4000, "y": GROUND - 48, "lo": 3920, "hi": 4140},
            {"type": "guard", "x": 4240, "y": GROUND - 48, "lo": 4160, "hi": 4400},
            {"type": "bat", "x": 4380, "y": GROUND - 200, "lo": 4200, "hi": 4620},
        ],
        "gems": [
            (400, GROUND - 120),
            (680, GROUND - 135),
            (1000, GROUND - 175),
            # Hidden oasis cliff gems
            (1580, GROUND - 290),
            (1620, GROUND - 290),
            (1660, GROUND - 290),
            (1960, GROUND - 125),
            (2840, GROUND - 150),
            (3460, GROUND - 120),
            (4250, GROUND - 155),
        ],
        "apples": [
            (260, GROUND - 30),
            (1760, GROUND - 30),
            (3300, GROUND - 30),
        ],
        "hearts": [(3490, GROUND - 36)],
    },

    # ------------------------------------------------------------------
    # 5. PALACE ROOFTOPS — Teach: Parry vs Mages, Charge vs Brutes; Mini-Boss
    # ------------------------------------------------------------------
    {
        "name": "Palace Rooftops",
        "theme": "palace",
        "world": 5600,
        "start": (80, GROUND - 52),
        "exit_x": 5460,
        "checkpoints": [1800, 3800],
        "ground_segments": [(0, 5600)],
        "music": "palace",
        "story": "Climb in via rooftops; guard captain blocks the way.",
        "teach": "L: Parry to reflect fireballs! Hold J (Charge) to crack Brute armor!",
        "platforms": [
            R(500, GROUND - 90, 160, 16),
            R(760, GROUND - 150, 160, 16),
            R(1100, GROUND - 90, 180, 16),
            R(1340, GROUND - 165, 160, 16),
            # Hidden spire gem alcove
            R(1520, GROUND - 245, 160, 16),
            R(1880, GROUND - 100, 180, 16),
            R(2180, GROUND - 155, 180, 16),
            R(2520, GROUND - 95, 200, 16),
            R(2840, GROUND - 155, 180, 16),
            R(3200, GROUND - 95, 160, 16),
            R(3420, GROUND - 175, 160, 16),
            R(3620, GROUND - 105, 180, 16),
            # Mini-boss terrace
            R(3950, GROUND - 90, 620, 16),
            R(4780, GROUND - 95, 220, 16),
            R(5120, GROUND - 140, 220, 16),
        ],
        "hazards": [],
        "moving": [],
        "vision_zones": [],
        "enemies": [
            # Teach parry vs mages
            {"type": "mage", "x": 1160, "y": GROUND - 90 - 48, "lo": 1110, "hi": 1260},
            {"type": "bat", "x": 1750, "y": GROUND - 190, "lo": 1620, "hi": 2040},
            {"type": "mage", "x": 2240, "y": GROUND - 155 - 48, "lo": 2190, "hi": 2340},
            # Brute test (needs charged attack)
            {"type": "brute", "x": 2600, "y": GROUND - 56, "lo": 2480, "hi": 2760},
            {"type": "archer", "x": 2900, "y": GROUND - 155 - 48, "lo": 2850, "hi": 2990},
            {"type": "mage", "x": 3480, "y": GROUND - 175 - 48, "lo": 3430, "hi": 3560},
            {"type": "brute", "x": 3660, "y": GROUND - 56, "lo": 3560, "hi": 3780},
        ],
        "gems": [
            (560, GROUND - 120),
            (820, GROUND - 180),
            # Hidden spire gems
            (1560, GROUND - 275),
            (1600, GROUND - 275),
            (1640, GROUND - 275),
            (1940, GROUND - 130),
            (2580, GROUND - 125),
            (3260, GROUND - 125),
            (4860, GROUND - 125),
            (5200, GROUND - 170),
        ],
        "apples": [
            (420, GROUND - 30),
            (2040, GROUND - 30),
            (3100, GROUND - 30),
        ],
        "hearts": [(3840, GROUND - 36)],
        "boss": {
            "x": 4280,
            "y": GROUND - 90 - 110,
            "hp": 6,
            "phases": 1,
            "name": "Captain of the Guard",
        },
    },

    # ------------------------------------------------------------------
    # 6. THRONE ROOM — Uses Everything; 2-Phase Final Boss (Melee/Parry -> Fireballs+Lava)
    # ------------------------------------------------------------------
    {
        "name": "Throne Room",
        "theme": "throne",
        "world": 3200,
        "start": (80, GROUND - 52),
        "exit_x": 3040,
        "checkpoints": [1400],
        "ground_segments": [(0, 3200)],
        "music": "throne",
        "story": "Confront the Vizier in front of the Sultan.",
        "teach": "Phase 1: Parry Vizier strikes! Phase 2: Stay on platforms above the lava!",
        "platforms": [
            R(360, GROUND - 90, 180, 16),
            R(620, GROUND - 165, 160, 16),
            # Hidden royal balcony gem alcove
            R(820, GROUND - 245, 170, 16),
            R(1120, GROUND - 95, 180, 16),
            # Throne Room Boss Arena safe platforms (vital during Phase 2 lava floor)
            R(1640, GROUND - 95, 220, 16),
            R(1940, GROUND - 155, 220, 16),
            R(2240, GROUND - 95, 220, 16),
            R(2540, GROUND - 155, 220, 16),
            R(2800, GROUND - 95, 200, 16),
        ],
        "hazards": [
            {"type": "spikes", "x": 540, "y": GROUND - 18, "w": 72, "h": 18},
        ],
        "moving": [],
        "vision_zones": [],
        "enemies": [
            {"type": "brute", "x": 460, "y": GROUND - 56, "lo": 360, "hi": 520},
            {"type": "mage", "x": 680, "y": GROUND - 165 - 48, "lo": 630, "hi": 760},
            {"type": "archer", "x": 1180, "y": GROUND - 95 - 48, "lo": 1130, "hi": 1280},
        ],
        "gems": [
            (420, GROUND - 120),
            # Hidden royal balcony gems
            (860, GROUND - 275),
            (900, GROUND - 275),
            (940, GROUND - 275),
            (1720, GROUND - 125),
            (2040, GROUND - 185),
            (2340, GROUND - 125),
            (2640, GROUND - 185),
        ],
        "apples": [
            (240, GROUND - 30),
            (1020, GROUND - 30),
        ],
        "hearts": [(1460, GROUND - 36)],
        "boss": {
            "x": 2360,
            "y": GROUND - 110,
            "hp": 10,
            "phases": 2,
            "name": "Grand Vizier",
        },
    },

    # ------------------------------------------------------------------
    # 7. SHADOW REALM — Plane of Darkness: Gothic Cathedral
    # Teach: Shadow enemies, phase mechanics, moonlight stealth
    # Boss: The Shadow Archbishop (3-phase)
    # ------------------------------------------------------------------
    {
        "name": "Shadow Realm",
        "theme": "shadow",
        "world": 6000,
        "start": (80, GROUND - 52),
        "exit_x": 5860,
        "checkpoints": [2000, 4000],
        "ground_segments": [(0, 6000)],
        "music": "shadow",
        "story": "The Vizier's true master awakens in the Shadow Realm.",
        "teach": "Shadows phase through walls! Moonlight reveals them. Parry to banish!",
        "platforms": [
            R(400, GROUND - 100, 180, 16),
            R(800, GROUND - 160, 160, 16),
            R(1200, GROUND - 220, 180, 16),
            R(1600, GROUND - 100, 200, 16),
            # Hidden crypt gem room
            R(1900, GROUND - 280, 160, 16),
            R(2100, GROUND - 340, 180, 16),
            R(2400, GROUND - 120, 200, 16),
            R(2800, GROUND - 180, 180, 16),
            R(3200, GROUND - 100, 220, 16),
            R(3600, GROUND - 160, 200, 16),
            # Cathedral nave
            R(4000, GROUND - 90, 600, 16),
            R(4700, GROUND - 150, 200, 16),
            R(5100, GROUND - 100, 200, 16),
            R(5400, GROUND - 180, 180, 16),
        ],
        "hazards": [
            {"type": "spikes", "x": 600, "y": GROUND - 18, "w": 80, "h": 18},
            {"type": "spikes", "x": 1400, "y": GROUND - 18, "w": 90, "h": 18},
            {"type": "spikes", "x": 3000, "y": GROUND - 18, "w": 100, "h": 18},
            {"type": "spikes", "x": 3800, "y": GROUND - 18, "w": 110, "h": 18},
            {"type": "spikes", "x": 4600, "y": GROUND - 18, "w": 120, "h": 18},
        ],
        "moving": [],
        "vision_zones": [
            {"kind": "moonlight", "x": 500, "y": GROUND - 200, "radius": 120},
            {"kind": "moonlight", "x": 1700, "y": GROUND - 200, "radius": 140},
            {"kind": "moonlight", "x": 3400, "y": GROUND - 200, "radius": 110},
            {"kind": "moonlight", "x": 4200, "y": GROUND - 200, "radius": 150},
            {"kind": "moonlight", "x": 5200, "y": GROUND - 200, "radius": 130},
        ],
        "enemies": [
            {"type": "shadow_guard", "x": 900, "y": GROUND - 48, "lo": 800, "hi": 1100},
            {"type": "wraith", "x": 1300, "y": GROUND - 180, "lo": 1200, "hi": 1500},
            {"type": "shadow_guard", "x": 1700, "y": GROUND - 48, "lo": 1600, "hi": 1900},
            {"type": "wraith", "x": 2200, "y": GROUND - 200, "lo": 2100, "hi": 2400},
            {"type": "shadow_mage", "x": 2600, "y": GROUND - 120 - 48, "lo": 2500, "hi": 2750},
            {"type": "shadow_brute", "x": 3000, "y": GROUND - 56, "lo": 2900, "hi": 3200},
            {"type": "wraith", "x": 3400, "y": GROUND - 180, "lo": 3300, "hi": 3600},
            # Cathedral guardians
            {"type": "shadow_guard", "x": 4300, "y": GROUND - 48, "lo": 4200, "hi": 4500},
            {"type": "shadow_guard", "x": 4550, "y": GROUND - 48, "lo": 4450, "hi": 4750},
            {"type": "shadow_mage", "x": 4800, "y": GROUND - 150 - 48, "lo": 4700, "hi": 4950},
            {"type": "shadow_brute", "x": 5200, "y": GROUND - 56, "lo": 5100, "hi": 5400},
        ],
        "gems": [
            (480, GROUND - 130),
            (880, GROUND - 190),
            (1280, GROUND - 250),
            (1680, GROUND - 130),
            # Hidden crypt gems
            (1940, GROUND - 310),
            (1980, GROUND - 310),
            (2020, GROUND - 310),
            (2140, GROUND - 370),
            (2180, GROUND - 370),
            (2220, GROUND - 370),
            (2480, GROUND - 150),
            (3280, GROUND - 130),
            (3680, GROUND - 190),
            (4080, GROUND - 120),
            (4780, GROUND - 180),
            (5180, GROUND - 130),
            (5480, GROUND - 210),
        ],
        "apples": [
            (320, GROUND - 30),
            (1500, GROUND - 30),
            (2900, GROUND - 30),
            (4100, GROUND - 30),
            (5000, GROUND - 30),
        ],
        "hearts": [(3900, GROUND - 36)],
        "boss": {
            "x": 4500,
            "y": GROUND - 90 - 140,
            "hp": 12,
            "phases": 3,
            "name": "Shadow Archbishop",
        },
    },

    # ------------------------------------------------------------------
    # 8. BONE WASTES — Plane of Death: Giant Ossuary
    # Teach: Bone constructs, skeletal archers, marrow pools
    # Boss: The Bone Colossus (2-phase, screen-filling)
    # ------------------------------------------------------------------
    {
        "name": "Bone Wastes",
        "theme": "bone",
        "world": 6500,
        "start": (80, GROUND - 52),
        "exit_x": 6360,
        "checkpoints": [2200, 4400],
        "ground_segments": [(0, 6500)],
        "music": "bone",
        "story": "The dead march for the Vizier. Their lord awaits.",
        "teach": "Bone enemies reform! Shatter them with charged attacks. Avoid marrow pools!",
        "platforms": [
            R(350, GROUND - 90, 160, 16),
            R(700, GROUND - 150, 180, 16),
            R(1100, GROUND - 220, 160, 16),
            R(1500, GROUND - 100, 200, 16),
            # Hidden ossuary
            R(1800, GROUND - 280, 150, 16),
            R(2000, GROUND - 350, 180, 16),
            R(2300, GROUND - 120, 200, 16),
            R(2700, GROUND - 180, 180, 16),
            R(3100, GROUND - 100, 220, 16),
            R(3500, GROUND - 160, 200, 16),
            # Rib cage arches (platforms on giant bones)
            R(3900, GROUND - 90, 500, 16),
            R(4500, GROUND - 150, 200, 16),
            R(4900, GROUND - 100, 220, 16),
            R(5300, GROUND - 180, 200, 16),
            R(5700, GROUND - 100, 200, 16),
            R(6000, GROUND - 160, 180, 16),
        ],
        "hazards": [
            {"type": "spikes", "x": 500, "y": GROUND - 18, "w": 85, "h": 18},
            {"type": "spikes", "x": 1300, "y": GROUND - 18, "w": 95, "h": 18},
            {"type": "spikes", "x": 2100, "y": GROUND - 18, "w": 85, "h": 18},
            {"type": "spikes", "x": 2900, "y": GROUND - 18, "w": 100, "h": 18},
            {"type": "spikes", "x": 3700, "y": GROUND - 18, "w": 110, "h": 18},
            {"type": "spikes", "x": 4300, "y": GROUND - 18, "w": 120, "h": 18},
            {"type": "spikes", "x": 5100, "y": GROUND - 18, "w": 110, "h": 18},
            {"type": "spikes", "x": 5500, "y": GROUND - 18, "w": 200, "h": 18},
            # Marrow pools (damaging liquid)
            {"type": "marrow", "x": 1000, "y": GROUND - 18, "w": 200, "h": 18},
            {"type": "marrow", "x": 2500, "y": GROUND - 18, "w": 300, "h": 18},
            {"type": "marrow", "x": 4100, "y": GROUND - 18, "w": 250, "h": 18},
            {"type": "marrow", "x": 5500, "y": GROUND - 18, "w": 200, "h": 18},
        ],
        "moving": [
            # Floating bone platforms
            {"x": 900, "y": GROUND - 140, "w": 140, "h": 16, "dx": 0, "dy": 80, "speed": 1.2, "style": "bone"},
            {"x": 1800, "y": GROUND - 180, "w": 140, "h": 16, "dx": 160, "dy": 0, "speed": 1.5, "style": "bone"},
            {"x": 3000, "y": GROUND - 140, "w": 150, "h": 16, "dx": 0, "dy": 100, "speed": 1.3, "style": "bone"},
            {"x": 4300, "y": GROUND - 150, "w": 150, "h": 16, "dx": 180, "dy": 0, "speed": 1.6, "style": "bone"},
            {"x": 5200, "y": GROUND - 160, "w": 140, "h": 16, "dx": 0, "dy": 80, "speed": 1.4, "style": "bone"},
        ],
        "vision_zones": [],
        "enemies": [
            {"type": "skeleton", "x": 800, "y": GROUND - 48, "lo": 700, "hi": 1000},
            {"type": "bone_archer", "x": 1200, "y": GROUND - 150 - 48, "lo": 1150, "hi": 1300},
            {"type": "skeleton", "x": 1600, "y": GROUND - 48, "lo": 1500, "hi": 1800},
            {"type": "bone_archer", "x": 2000, "y": GROUND - 220 - 48, "lo": 1900, "hi": 2150},
            {"type": "bone_mage", "x": 2400, "y": GROUND - 120 - 48, "lo": 2300, "hi": 2550},
            {"type": "bone_brute", "x": 2800, "y": GROUND - 56, "lo": 2700, "hi": 3000},
            {"type": "skeleton", "x": 3200, "y": GROUND - 48, "lo": 3100, "hi": 3400},
            {"type": "bone_archer", "x": 3600, "y": GROUND - 160 - 48, "lo": 3500, "hi": 3750},
            # Rib cage guardians
            {"type": "skeleton", "x": 4000, "y": GROUND - 48, "lo": 3900, "hi": 4200},
            {"type": "bone_archer", "x": 4200, "y": GROUND - 48, "lo": 4100, "hi": 4400},
            {"type": "bone_mage", "x": 4600, "y": GROUND - 150 - 48, "lo": 4500, "hi": 4750},
            {"type": "bone_brute", "x": 5000, "y": GROUND - 56, "lo": 4900, "hi": 5200},
            {"type": "bone_archer", "x": 5400, "y": GROUND - 180 - 48, "lo": 5300, "hi": 5600},
            {"type": "skeleton", "x": 5800, "y": GROUND - 48, "lo": 5700, "hi": 6000},
        ],
        "gems": [
            (430, GROUND - 120),
            (780, GROUND - 180),
            (1180, GROUND - 250),
            (1580, GROUND - 130),
            # Hidden ossuary gems
            (1840, GROUND - 310),
            (1880, GROUND - 310),
            (1920, GROUND - 310),
            (2040, GROUND - 380),
            (2080, GROUND - 380),
            (2120, GROUND - 380),
            (2380, GROUND - 150),
            (2780, GROUND - 210),
            (3180, GROUND - 130),
            (3580, GROUND - 190),
            (3980, GROUND - 120),
            (4580, GROUND - 180),
            (4980, GROUND - 130),
            (5380, GROUND - 210),
            (6080, GROUND - 190),
        ],
        "apples": [
            (250, GROUND - 30),
            (1400, GROUND - 30),
            (2600, GROUND - 30),
            (3800, GROUND - 30),
            (4800, GROUND - 30),
            (5600, GROUND - 30),
        ],
        "hearts": [(4200, GROUND - 36)],
        "boss": {
            "x": 5200,
            "y": GROUND - 110 - 180,
            "hp": 15,
            "phases": 2,
            "name": "Bone Colossus",
        },
    },

    # ------------------------------------------------------------------
    # 9. VOID BETWEEN — Plane of Nothingness: Cosmic Rift
    # Teach: Void physics, reality shifts, cosmic entities
    # Boss: The Void Sovereign (3-phase, reality-warping)
    # ------------------------------------------------------------------
    {
        "name": "Void Between",
        "theme": "void",
        "world": 7000,
        "start": (80, GROUND - 52),
        "exit_x": 6860,
        "checkpoints": [2400, 4800],
        "ground_segments": [(0, 7000)],
        "music": "void",
        "story": "Beyond death lies the Void. The Sovereign waits at the end of all things.",
        "teach": "Reality fractures! Platforms phase in/out. Void Walkers teleport. Survive the unmaking!",
        "platforms": [
            R(300, GROUND - 100, 160, 16),
            R(650, GROUND - 170, 180, 16),
            R(1000, GROUND - 240, 160, 16),
            R(1350, GROUND - 110, 200, 16),
            # Hidden void cache
            R(1650, GROUND - 300, 150, 16),
            R(1850, GROUND - 380, 180, 16),
            R(2150, GROUND - 130, 200, 16),
            R(2500, GROUND - 190, 180, 16),
            R(2900, GROUND - 110, 220, 16),
            R(3300, GROUND - 170, 200, 16),
            # Reality islands
            R(3700, GROUND - 90, 500, 16),
            R(4300, GROUND - 150, 200, 16),
            R(4700, GROUND - 110, 220, 16),
            R(5100, GROUND - 190, 200, 16),
            R(5500, GROUND - 110, 200, 16),
            R(5900, GROUND - 170, 180, 16),
            R(6300, GROUND - 110, 200, 16),
            R(6600, GROUND - 170, 180, 16),
        ],
        "hazards": [
            {"type": "spikes", "x": 450, "y": GROUND - 18, "w": 80, "h": 18},
            {"type": "spikes", "x": 1150, "y": GROUND - 18, "w": 90, "h": 18},
            {"type": "spikes", "x": 1950, "y": GROUND - 18, "w": 80, "h": 18},
            {"type": "spikes", "x": 2700, "y": GROUND - 18, "w": 100, "h": 18},
            {"type": "spikes", "x": 3500, "y": GROUND - 18, "w": 110, "h": 18},
            {"type": "spikes", "x": 4100, "y": GROUND - 18, "w": 120, "h": 18},
            {"type": "spikes", "x": 4900, "y": GROUND - 18, "w": 110, "h": 18},
            {"type": "spikes", "x": 5700, "y": GROUND - 18, "w": 120, "h": 18},
            # Void rifts (instant death / teleport)
            {"type": "rift", "x": 800, "y": GROUND - 18, "w": 60, "h": 18},
            {"type": "rift", "x": 2000, "y": GROUND - 18, "w": 80, "h": 18},
            {"type": "rift", "x": 3200, "y": GROUND - 18, "w": 70, "h": 18},
            {"type": "rift", "x": 4500, "y": GROUND - 18, "w": 90, "h": 18},
            {"type": "rift", "x": 5400, "y": GROUND - 18, "w": 80, "h": 18},
            {"type": "rift", "x": 6200, "y": GROUND - 18, "w": 100, "h": 18},
        ],
        "moving": [
            # Phasing platforms (fade in/out)
            {"x": 850, "y": GROUND - 150, "w": 140, "h": 16, "dx": 0, "dy": 0, "speed": 2.0, "style": "phase", "phase_offset": 0.0},
            {"x": 1400, "y": GROUND - 200, "w": 140, "h": 16, "dx": 0, "dy": 0, "speed": 2.0, "style": "phase", "phase_offset": 1.57},
            {"x": 2200, "y": GROUND - 150, "w": 150, "h": 16, "dx": 0, "dy": 0, "speed": 1.5, "style": "phase", "phase_offset": 3.14},
            {"x": 3000, "y": GROUND - 180, "w": 150, "h": 16, "dx": 0, "dy": 0, "speed": 1.5, "style": "phase", "phase_offset": 4.71},
            {"x": 3800, "y": GROUND - 150, "w": 140, "h": 16, "dx": 0, "dy": 0, "speed": 2.5, "style": "phase", "phase_offset": 0.0},
            {"x": 4600, "y": GROUND - 180, "w": 150, "h": 16, "dx": 0, "dy": 0, "speed": 2.5, "style": "phase", "phase_offset": 1.57},
            {"x": 5300, "y": GROUND - 150, "w": 140, "h": 16, "dx": 0, "dy": 0, "speed": 2.0, "style": "phase", "phase_offset": 3.14},
            {"x": 6000, "y": GROUND - 180, "w": 150, "h": 16, "dx": 0, "dy": 0, "speed": 2.0, "style": "phase", "phase_offset": 4.71},
        ],
        "vision_zones": [],
        "enemies": [
            {"type": "void_walker", "x": 750, "y": GROUND - 48, "lo": 650, "hi": 950},
            {"type": "void_mage", "x": 1150, "y": GROUND - 170 - 48, "lo": 1050, "hi": 1300},
            {"type": "void_walker", "x": 1550, "y": GROUND - 48, "lo": 1450, "hi": 1750},
            {"type": "void_brute", "x": 1950, "y": GROUND - 56, "lo": 1850, "hi": 2150},
            {"type": "void_mage", "x": 2350, "y": GROUND - 130 - 48, "lo": 2250, "hi": 2500},
            {"type": "void_walker", "x": 2750, "y": GROUND - 48, "lo": 2650, "hi": 2950},
            {"type": "void_brute", "x": 3150, "y": GROUND - 56, "lo": 3050, "hi": 3350},
            # Reality islands guardians
            {"type": "void_walker", "x": 3800, "y": GROUND - 48, "lo": 3700, "hi": 4000},
            {"type": "void_mage", "x": 4000, "y": GROUND - 48, "lo": 3900, "hi": 4200},
            {"type": "void_brute", "x": 4400, "y": GROUND - 56, "lo": 4300, "hi": 4600},
            {"type": "void_mage", "x": 4800, "y": GROUND - 150 - 48, "lo": 4700, "hi": 4950},
            {"type": "void_walker", "x": 5200, "y": GROUND - 48, "lo": 5100, "hi": 5400},
            {"type": "void_brute", "x": 5600, "y": GROUND - 56, "lo": 5500, "hi": 5800},
            {"type": "void_mage", "x": 6000, "y": GROUND - 170 - 48, "lo": 5900, "hi": 6200},
            {"type": "void_walker", "x": 6400, "y": GROUND - 48, "lo": 6300, "hi": 6600},
        ],
        "gems": [
            (380, GROUND - 130),
            (730, GROUND - 200),
            (1080, GROUND - 270),
            (1430, GROUND - 140),
            # Hidden void cache gems
            (1690, GROUND - 330),
            (1730, GROUND - 330),
            (1770, GROUND - 330),
            (1890, GROUND - 410),
            (1930, GROUND - 410),
            (1970, GROUND - 410),
            (2230, GROUND - 160),
            (2580, GROUND - 220),
            (2980, GROUND - 140),
            (3380, GROUND - 200),
            (3780, GROUND - 120),
            (4380, GROUND - 180),
            (4780, GROUND - 140),
            (5180, GROUND - 220),
            (5580, GROUND - 140),
            (5980, GROUND - 200),
            (6380, GROUND - 140),
            (6680, GROUND - 200),
        ],
        "apples": [
            (200, GROUND - 30),
            (1250, GROUND - 30),
            (2300, GROUND - 30),
            (3400, GROUND - 30),
            (4400, GROUND - 30),
            (5400, GROUND - 30),
            (6200, GROUND - 30),
        ],
        "hearts": [(4500, GROUND - 36)],
        "boss": {
            "x": 5400,
            "y": GROUND - 110 - 200,
            "hp": 18,
            "phases": 3,
            "name": "Void Sovereign",
        },
    },
]
