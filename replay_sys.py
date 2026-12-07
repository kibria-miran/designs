"""
replay_sys.py — Input abstraction, replay recording/playback, file I/O.
"""

import os
import json
import time
import pygame

from config import (
    REPLAY_DIR, JOYSTICKS, W, H,
    JUMP_VEL, COMBO_TIMEOUT,
    SWORD_STARTUP, SWORD_ACTIVE, SWORD_RECOVERY,
    PARRY_STARTUP, PARRY_ACTIVE, PARRY_RECOVERY,
    ROLL_FRAMES, ROLL_CD, ROLL_SPEED, STEALTH_FRAMES,
    GROUND,
)
from save import SAVE


# ---------------------------------------------------------------------------
# Minimal on_floor to avoid circular import with entities.py
# ---------------------------------------------------------------------------
def _on_floor(g):
    p = g["p"]
    segments = g.get("ground_segments", [(0, g.get("world", 10**9))])
    if p.bottom >= GROUND and any(p.right > left and p.left < right for left, right in segments):
        return True
    for pl in g["platforms"]:
        if pl.top == p.bottom and p.right > pl.left and p.left < pl.right:
            return True
    for cp in g.get("collapsing_platforms", ()):
        if cp["state"] != "fallen":
            pl = cp["rect"]
            if pl.top == p.bottom and p.right > pl.left and p.left < pl.right:
                return True
    for mp in g.get("moving_platforms", ()):
        pl = mp["rect"]
        if pl.top == p.bottom and p.right > pl.left and p.left < pl.right:
            return True
    return False


class Input:
    def __init__(self):
        self.left = False
        self.right = False
        self.up = False
        self.down = False
        self.jump = False
        self.sword = False
        self.parry = False
        self.apple = False
        self.roll = False
        self.stealth = False
        self.pause = False

    def reset(self):
        self.left = self.right = self.up = self.down = False
        self.jump = self.sword = self.parry = self.apple = False
        self.roll = self.stealth = self.pause = False

    def refresh(self, keys):
        self.reset()
        self.left    = bool(keys[pygame.K_a] or keys[pygame.K_LEFT])
        self.right   = bool(keys[pygame.K_d] or keys[pygame.K_RIGHT])
        self.up      = bool(keys[pygame.K_w] or keys[pygame.K_UP])
        self.down    = bool(keys[pygame.K_s] or keys[pygame.K_DOWN])
        self.jump    = bool(keys[pygame.K_w] or keys[pygame.K_UP] or keys[pygame.K_SPACE])
        self.sword   = bool(keys[pygame.K_j])
        self.parry   = bool(keys[pygame.K_l])
        self.apple   = bool(keys[pygame.K_k])
        self.roll    = bool(keys[pygame.K_i])
        self.stealth = bool(keys[pygame.K_s])

        if SAVE.get("use_controller", True) and JOYSTICKS:
            js = JOYSTICKS[0]
            try:
                if js.get_numaxes() >= 2:
                    ax = js.get_axis(0)
                    ay = js.get_axis(1)
                    if ax < -0.3: self.left  = True
                    if ax >  0.3: self.right = True
                    if ay < -0.3: self.up    = True
                    if ay >  0.3: self.down  = True
                if js.get_numhats() > 0:
                    hx, hy = js.get_hat(0)
                    if hx < 0: self.left  = True
                    if hx > 0: self.right = True
                    if hy > 0: self.up    = True
                    if hy < 0: self.down  = True
                nb = js.get_numbuttons()
                if nb > 0 and js.get_button(0): self.jump    = True
                if nb > 1 and js.get_button(1): self.sword   = True
                if nb > 2 and js.get_button(2): self.roll    = True
                if nb > 3 and js.get_button(3): self.parry   = True
                if nb > 4 and js.get_button(4): self.apple   = True
                if nb > 5 and js.get_button(5): self.stealth = True
                if nb > 7 and js.get_button(7): self.pause   = True
            except Exception:
                pass


INPUT = Input()


def trigger_player_action(g, action):
    # Import here to avoid circular dependency at module load time.
    from audio import play

    if action == "jump" and _on_floor(g) and g["state"] == "idle":
        g["vy"] = JUMP_VEL
        g["state"] = "jumping"
        play("jump")
    elif action == "sword" and g["state"] == "idle":
        g["state"] = "charging"
        g["state_t"] = 0
        g["attack_hits"].clear()
        g["charging"] = True
        g["charge"] = 0
        g["attack_chain"] = (g["attack_chain"] % 3) + 1
        g["attack_chain_t"] = COMBO_TIMEOUT
        play("charge")
    elif action == "release_charge" and g["state"] == "charging":
        g["charging"] = False
        g["attack_charge"] = g["charge"]
        g["attack_damage"] = 3 if g["charge"] >= 40 else (2 if g["charge"] >= 20 else 1)
        g["state"] = "attacking"
        g["state_t"] = 0
        g["attack_hits"].clear()
        play("sword_heavy" if g["attack_damage"] > 1 else "sword")
    elif action == "parry" and g["state"] == "idle" and g["parry_cd"] <= 0:
        g["state"] = "parrying"
        g["state_t"] = 0
        g["parry_active"] = 0
        g["parry_resolved"] = False
        g["parry_cd"] = 30
        play("parry")
    elif action == "apple" and (g["apples"] > 0 or g.get("endless_mode")):
        # Endless Runs have unlimited apple ammo.
        if not g.get("endless_mode"):
            g["apples"] -= 1
        g["shots"].append([g["p"].centerx, g["p"].y + 20, g["face"]])
        play("throw")
    elif action == "roll" and g["roll_cd"] <= 0 and _on_floor(g) and g["state"] == "idle":
        g["state"] = "rolling"
        g["roll_t"] = ROLL_FRAMES
        g["roll_cd"] = ROLL_CD
        g["inv"] = 15
        play("roll")
    elif action == "stealth" and g["stealth"] <= 0:
        if g.get("stealth_unlocked", True):
            g["stealth"] = STEALTH_FRAMES
            play("stealth")
        else:
            play("block")


class Replay:
    def __init__(self, level, seed=None):
        self.level = int(level)
        self.seed = int(seed if seed is not None else __import__("random").SystemRandom().randrange(1, 2**31))
        self.start_time = time.time()
        self.events = []
        self.pose_snapshots = []
        self.frame = 0
        self.finished = False
        self.result = None
        self.final_stats = {}

    def record_action(self, action):
        self.events.append((self.frame, action))

    def snapshot(self, g):
        if self.frame % 30 == 0:
            self.pose_snapshots.append(
                (self.frame, g["p"].x, g["p"].y, g["vy"], g["face"]))

    def finish(self, result, stats):
        self.finished = True
        self.result = result
        self.final_stats = stats

    def to_dict(self):
        return {
            "level":        self.level,
            "seed":         self.seed,
            "duration":     time.time() - self.start_time,
            "frame_count":  self.frame,
            "events":       self.events,
            "snapshots":    self.pose_snapshots,
            "result":       self.result,
            "stats":        self.final_stats,
            "endless_mode": self.final_stats.get("endless_mode", False),
            "date":         time.strftime("%Y-%m-%d %H:%M"),
        }


def save_replay(replay):
    try:
        os.makedirs(REPLAY_DIR, exist_ok=True)
        name = f"run_{time.time_ns()}_L{replay.level + 1}.json"
        path = os.path.join(REPLAY_DIR, name)
        with open(path, "w") as f:
            json.dump(replay.to_dict(), f)
        return path
    except Exception:
        return None


def list_replays():
    try:
        os.makedirs(REPLAY_DIR, exist_ok=True)
        files = [f for f in os.listdir(REPLAY_DIR) if f.endswith(".json")]
        result = []
        for f in files:
            try:
                with open(os.path.join(REPLAY_DIR, f)) as fh:
                    data = json.load(fh)
                result.append((f, data))
            except Exception:
                continue
        result.sort(key=lambda x: x[0], reverse=True)
        return result
    except Exception:
        return []


def delete_replay(filename):
    try:
        # Only delete replay files from the replay directory, never arbitrary paths.
        filename = os.path.basename(str(filename))
        if not filename.endswith(".json"):
            return
        os.remove(os.path.join(REPLAY_DIR, filename))
    except Exception:
        pass
