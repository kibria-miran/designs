"""Persistent save data with safe migration and atomic writes."""
import json
import os
import tempfile
from config import SAVE_DIR, SAVE_FILE, NUM_LEVELS

DEFAULT_SAVE = {
 "version": 5, "unlocked": 1, "completed": [], "best_score": {}, "best_combo": 0, "grades": {},
 "volume_master": 0.7, "volume_music": 0.5, "volume_sfx": 0.7, "achievements": [], "best_times": {},
 "use_controller": True, "use_sprites": True,
}

def _normalise(data):
 out = dict(DEFAULT_SAVE)
 if isinstance(data, dict):
  out.update(data)
 try: out["unlocked"] = max(1, min(NUM_LEVELS, int(out["unlocked"])))
 except (TypeError, ValueError): out["unlocked"] = 1
 for key in ("volume_master", "volume_music", "volume_sfx"):
  try: out[key] = max(0.0, min(1.0, float(out[key])))
  except (TypeError, ValueError): out[key] = DEFAULT_SAVE[key]
 for key in ("completed", "achievements"):
  if not isinstance(out.get(key), list): out[key] = []
 for key in ("best_score", "best_times", "grades"):
  if not isinstance(out.get(key), dict): out[key] = {}
 out["version"] = DEFAULT_SAVE["version"]
 return out

def load_save():
 os.makedirs(SAVE_DIR, exist_ok=True)
 try:
  with open(SAVE_FILE, "r", encoding="utf-8") as fh:
   return _normalise(json.load(fh))
 except (OSError, ValueError, TypeError):
  return dict(DEFAULT_SAVE)

def write_save(data):
 os.makedirs(SAVE_DIR, exist_ok=True)
 fd, temp_path = tempfile.mkstemp(prefix="save_", suffix=".tmp", dir=SAVE_DIR)
 try:
  with os.fdopen(fd, "w", encoding="utf-8") as fh:
   json.dump(_normalise(data), fh, indent=2, sort_keys=True)
   fh.flush(); os.fsync(fh.fileno())
  os.replace(temp_path, SAVE_FILE)
  return True
 except (OSError, TypeError, ValueError):
  try: os.unlink(temp_path)
  except OSError: pass
  return False

SAVE = load_save()
ACHIEVEMENTS = {
 "first_blood": ("First Blood", "Defeat any enemy"),
 "no_damage_l1": ("Dungeon Master", "Clear Level 1 without taking damage"),
 "no_damage_l2": ("Fire Walker", "Clear Level 2 without taking damage"),
 "no_damage_l3": ("Shadow Merchant", "Clear Level 3 without taking damage"),
 "stealth_bazaar": ("Ghost of the Bazaar", "Clear Level 3 without raising the alarm"),
 "combo_x5": ("Combo King", "Reach x5 combo"),
 "all_gems_l1": ("Gem Hunter", "Collect all gems in Level 1"),
 "all_gems_l2": ("Magma Miner", "Collect all gems in Level 2"),
 "all_gems_l3": ("Bazaar Collector", "Collect all gems in Level 3"),
 "boss_flawless": ("Untouchable", "Defeat a boss without taking damage"),
 "speedrun_l1": ("Speed Demon", "Clear Level 1 under 60 seconds"),
 "speedrun_l3": ("Night Runner", "Clear Level 3 under 120 seconds"),
 "champion": ("Savior of Agrabah", "Expose the Grand Vizier in Level 6"),
}
TOAST = {"text": "", "timer": 0}

def unlock_achievement(key):
 if key not in SAVE["achievements"]:
  SAVE["achievements"].append(key)
  write_save(SAVE)
  name, _ = ACHIEVEMENTS.get(key, (key, ""))
  TOAST["text"] = f"Achievement Unlocked: {name}"
  TOAST["timer"] = 180
  return True
 return False
