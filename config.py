"""
config.py — Constants, pygame init, global singletons.
"""

import math
import random
import struct
import sys
import os
import json
import array
import time

import pygame

# ---------------------------------------------------------------
# DIMENSIONS / PATHS
# ---------------------------------------------------------------
W, H = 960, 540
GROUND = 460
FPS = 60
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
USER_DATA_DIR = os.path.join(os.path.expanduser("~"), ".aladdin_tactics")
SAVE_DIR = USER_DATA_DIR
SAVE_FILE = os.path.join(SAVE_DIR, "save.json")
REPLAY_DIR = os.path.join(SAVE_DIR, "replays")
# Ship assets with the game. User-provided overrides can live here too.
ASSET_DIR = os.path.join(BASE_DIR, "assets")
SPRITE_DIR = os.path.join(ASSET_DIR, "sprites")

# ---------------------------------------------------------------
# PLAYER PHYSICS
# ---------------------------------------------------------------
PLAYER_SPEED  = 6
STEALTH_SPEED = 4
GRAVITY       = 0.8
MAX_FALL      = 18
JUMP_VEL      = -15

INVULN_FRAMES   = 90
COMBO_TIMEOUT   = 120
SWORD_STARTUP   = 5
SWORD_ACTIVE    = 5
SWORD_RECOVERY  = 12
PARRY_STARTUP   = 3
PARRY_ACTIVE    = 8
PARRY_RECOVERY  = 18
ROLL_FRAMES     = 18
ROLL_CD         = 60
ROLL_SPEED      = 14
STEALTH_FRAMES  = 180
CHARGE_MAX      = 60
CHARGE_MIN      = 20
CHARGE_HEAVY    = 40

NUM_LEVELS = 9

# ---------------------------------------------------------------
# ENDLESS RUN
# ---------------------------------------------------------------
ENDLESS_KILL_GOAL    = 2000   # clear the run after this many kills
ENDLESS_BOSS_INTERVAL = 300   # a boss appears at each kill milestone
ENDLESS_THEME_FADE   = 50     # frames spent cross-fading between endless biomes

# ---------------------------------------------------------------
# ENEMY CONSTANTS
# ---------------------------------------------------------------
GUARD_HP            = 2
BAT_HP              = 1
MAGE_HP             = 3
ARCHER_HP           = 2
BRUTE_HP            = 4

# Shadow Realm enemies
SHADOW_GUARD_HP     = 3
WRAITH_HP           = 2
SHADOW_MAGE_HP      = 4
SHADOW_BRUTE_HP     = 6

# Bone Wastes enemies
SKELETON_HP         = 2
BONE_ARCHER_HP      = 2
BONE_MAGE_HP        = 3
BONE_BRUTE_HP       = 5

# Void Between enemies
VOID_WALKER_HP      = 3
VOID_MAGE_HP        = 4
VOID_BRUTE_HP       = 7

GUARD_TELEGRAPH     = 18
BRUTE_TELEGRAPH     = 26
MAGE_CHARGE         = 36
ARCHER_CHARGE       = 40
FIREBALL_SPEED      = 4.5
ARROW_SPEED         = 7.5
BOSS_FIREBALL_SPEED = 4.5

# New enemy telegraph times
SHADOW_TELEGRAPH    = 14
WRAITH_DIVE_CD      = 80
SHADOW_MAGE_CHARGE  = 30
BONE_ARCHER_CHARGE  = 35
BONE_MAGE_CHARGE    = 32
BONE_BRUTE_TELEGRAPH = 22
VOID_WALKER_TELEPORT_CD = 60
VOID_MAGE_CHARGE    = 28
VOID_BRUTE_TELEGRAPH = 20

# ---------------------------------------------------------------
# COLOURS
# ---------------------------------------------------------------
GOLD  = (240, 200, 100)
RED   = (200,  40,  40)
GREEN = ( 80, 220, 120)
BLUE  = ( 80, 160, 255)
WHITE = (240, 240, 240)
DARK  = ( 15,  10,  35)

# ---------------------------------------------------------------
# PYGAME INIT
# ---------------------------------------------------------------
try:
    pygame.mixer.pre_init(22050, -16, 1, 512)
except pygame.error:
    pass

pygame.init()

try:
    pygame.mixer.init(22050, -16, 1, 512)
except pygame.error:
    pass

pygame.joystick.init()
JOYSTICKS = []
for _i in range(pygame.joystick.get_count()):
    try:
        _js = pygame.joystick.Joystick(_i)
        _js.init()
        JOYSTICKS.append(_js)
    except Exception:
        pass

screen = pygame.display.set_mode((W, H))
pygame.display.set_caption("Desert Rogue: Endless Sands")
clock = pygame.time.Clock()

font  = pygame.font.SysFont("georgia", 24, bold=True)
small = pygame.font.SysFont("georgia", 15)
tiny  = pygame.font.SysFont("georgia", 12)
big   = pygame.font.SysFont("georgia", 52, bold=True)
huge  = pygame.font.SysFont("georgia", 88, bold=True)
mono  = pygame.font.SysFont("courier", 14)
