"""
levels.py — Level definitions.
"""

import pygame
from config import GROUND


def R(x, y, w, h):
    return pygame.Rect(x, y, w, h)


LEVELS = [
    {
        "name": "Dungeon Depths", "theme": "dungeon", "world": 4000,
        "start": (80, GROUND - 52), "exit_x": 3860,
        "checkpoints": [1200, 2600], "ground_segments": [(0, 4000)], "music": "dungeon",
        "platforms": [
            R(300, GROUND - 90, 160, 16),  R(820, GROUND - 90, 140, 16),
            R(1000, GROUND - 150, 140, 16), R(1180, GROUND - 210, 140, 16),
            R(1500, GROUND - 90, 160, 16),  R(1720, GROUND - 150, 160, 16),
            R(1950, GROUND - 110, 180, 16), R(2200, GROUND - 180, 180, 16),
            R(2450, GROUND - 90, 200, 16),  R(2650, GROUND - 90, 120, 16),
            R(2650, GROUND - 170, 120, 16), R(2650, GROUND - 250, 160, 16),
            R(3100, GROUND - 90, 180, 16),  R(3350, GROUND - 150, 180, 16),
            R(3550, GROUND - 90, 200, 16),
        ],
        "enemies": [
            {"type": "guard", "x": 950,  "y": GROUND - 48, "lo": 820,  "hi": 1200},
            {"type": "guard", "x": 2050, "y": GROUND - 48, "lo": 1950, "hi": 2350},
            {"type": "guard", "x": 2300, "y": GROUND - 180, "lo": 2200, "hi": 2370},
            {"type": "guard", "x": 2520, "y": GROUND - 90,  "lo": 2450, "hi": 2650},
            {"type": "guard", "x": 3200, "y": GROUND - 48,  "lo": 3100, "hi": 3400},
            {"type": "guard", "x": 3430, "y": GROUND - 150, "lo": 3350, "hi": 3520},
            {"type": "guard", "x": 3650, "y": GROUND - 48,  "lo": 3550, "hi": 3800},
        ],
        "gems": [
            (380, GROUND - 120), (1040, GROUND - 180), (1220, GROUND - 240),
            (1520, GROUND - 120), (1760, GROUND - 180),
            (2700, GROUND - 120), (2700, GROUND - 200), (2700, GROUND - 280),
            (3150, GROUND - 120), (3400, GROUND - 180), (3600, GROUND - 120),
        ],
        "apples": [(720, GROUND - 30), (1880, GROUND - 30), (2900, GROUND - 30)],
        "hearts": [(2700, GROUND - 290)],
    },
    {
        "name": "Lava Escape", "theme": "lava", "world": 4800,
        "start": (80, GROUND - 52), "exit_x": 4660,
        "checkpoints": [1500, 3000, 4300], "lava": True, "music": "lava",
        # Safe ground islands; gaps expose the lava below. Platforms bridge these gaps.
        "ground_segments": [(0, 420), (1120, 1400), (1850, 2150), (2800, 3050), (3600, 3900), (4550, 4800)],
        "platforms": [
            R(500,  GROUND - 90,  140, 16), R(740,  GROUND - 150, 140, 16),
            R(980,  GROUND - 90,  160, 16), R(1250, GROUND - 150, 140, 16),
            R(1450, GROUND - 90,  160, 16), R(1700, GROUND - 150, 160, 16),
            R(1950, GROUND - 90,  160, 16), R(2200, GROUND - 150, 160, 16),
            R(2450, GROUND - 90,  160, 16), R(2700, GROUND - 180, 160, 16),
            R(2950, GROUND - 90,  160, 16), R(3100, GROUND - 200, 160, 16),
            R(3250, GROUND - 140, 160, 16), R(3400, GROUND - 90,  160, 16),
            R(3700, GROUND - 150, 180, 16), R(3950, GROUND - 90,  180, 16),
            R(4250, GROUND - 150, 180, 16), R(4450, GROUND - 90,  200, 16),
        ],
        "enemies": [
            {"type": "bat",   "x": 900,  "y": GROUND - 160, "lo": 700,  "hi": 1100},
            {"type": "guard", "x": 1520, "y": GROUND - 48,  "lo": 1450, "hi": 1650},
            {"type": "bat",   "x": 1950, "y": GROUND - 200, "lo": 1800, "hi": 2200},
            {"type": "bat",   "x": 2300, "y": GROUND - 180, "lo": 2200, "hi": 2500},
            {"type": "bat",   "x": 2600, "y": GROUND - 160, "lo": 2450, "hi": 2800},
            {"type": "guard", "x": 3000, "y": GROUND - 48,  "lo": 2950, "hi": 3200},
            {"type": "bat",   "x": 3200, "y": GROUND - 200, "lo": 3100, "hi": 3450},
            {"type": "mage",  "x": 3800, "y": GROUND - 48,  "lo": 3700, "hi": 3900},
            {"type": "guard", "x": 4100, "y": GROUND - 48,  "lo": 3950, "hi": 4300},
            {"type": "guard", "x": 4350, "y": GROUND - 150, "lo": 4250, "hi": 4430},
        ],
        "gems": [
            (540,  GROUND - 120), (780,  GROUND - 180), (1020, GROUND - 120),
            (1290, GROUND - 180), (1490, GROUND - 120), (1740, GROUND - 180),
            (1990, GROUND - 120), (2240, GROUND - 180), (2740, GROUND - 210),
            (3140, GROUND - 230), (3290, GROUND - 170), (3740, GROUND - 180),
            (3990, GROUND - 120), (4290, GROUND - 180),
        ],
        "apples": [
            (650,  GROUND - 30), (2000, GROUND - 30),
            (3300, GROUND - 30), (4450, GROUND - 120),
        ],
        "hearts": [(3150, GROUND - 240)],
        "embers": [600, 900, 1300, 1700, 2100, 2600, 3000, 3400, 3800, 4100],
    },
    {
        "name": "Palace Rooftops", "theme": "palace", "world": 5600,
        "start": (80, GROUND - 52), "exit_x": 5460,
        "checkpoints": [1800, 3400, 4600], "ground_segments": [(0, 5600)], "music": "palace",
        "platforms": [
            R(500,  GROUND - 90,  160, 16), R(760,  GROUND - 150, 160, 16),
            R(1100, GROUND - 90,  160, 16), R(1300, GROUND - 150, 200, 16),
            R(1650, GROUND - 90,  180, 16), R(1900, GROUND - 150, 180, 16),
            R(2150, GROUND - 90,  180, 16), R(2400, GROUND - 110, 200, 16),
            R(2650, GROUND - 180, 200, 16), R(2900, GROUND - 90,  200, 16),
            R(3150, GROUND - 150, 200, 16), R(3450, GROUND - 90,  140, 16),
            R(3500, GROUND - 170, 140, 16), R(3450, GROUND - 250, 140, 16),
            R(3500, GROUND - 330, 140, 16), R(3450, GROUND - 410, 200, 16),
            R(3900, GROUND - 90,  600, 16), R(4700, GROUND - 90,  200, 16),
            R(4950, GROUND - 150, 200, 16), R(5200, GROUND - 90,  300, 16),
        ],
        "enemies": [
            {"type": "mage",  "x": 1150, "y": GROUND - 48,  "lo": 1100, "hi": 1250},
            {"type": "bat",   "x": 1750, "y": GROUND - 200, "lo": 1650, "hi": 2100},
            {"type": "bat",   "x": 2000, "y": GROUND - 160, "lo": 1900, "hi": 2300},
            {"type": "guard", "x": 2200, "y": GROUND - 48,  "lo": 2150, "hi": 2330},
            {"type": "guard", "x": 2450, "y": GROUND - 48,  "lo": 2400, "hi": 2600},
            {"type": "mage",  "x": 2700, "y": GROUND - 180, "lo": 2650, "hi": 2850},
            {"type": "bat",   "x": 2900, "y": GROUND - 200, "lo": 2900, "hi": 3150},
            {"type": "guard", "x": 3250, "y": GROUND - 150, "lo": 3150, "hi": 3350},
            {"type": "bat",   "x": 3520, "y": GROUND - 200, "lo": 3450, "hi": 3640},
            {"type": "guard", "x": 3550, "y": GROUND - 410, "lo": 3450, "hi": 3650},
        ],
        "gems": [
            (540,  GROUND - 120), (800,  GROUND - 180), (1140, GROUND - 120),
            (1340, GROUND - 180), (1690, GROUND - 120), (1940, GROUND - 180),
            (2440, GROUND - 140), (2690, GROUND - 210), (2940, GROUND - 120),
            (3490, GROUND - 120), (3540, GROUND - 200), (3490, GROUND - 280),
            (3540, GROUND - 360), (3540, GROUND - 440),
            (4750, GROUND - 120), (4990, GROUND - 180), (5250, GROUND - 120),
        ],
        "apples": [
            (650,  GROUND - 30), (2050, GROUND - 30),
            (3000, GROUND - 30), (4750, GROUND - 30),
        ],
        "hearts": [(3540, GROUND - 450)],
        "boss": {"x": 4200, "y": GROUND - 90 - 110, "hp": 6},
    },
]
