"""Static checks that can run before Pygame is installed."""
import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
modules = [
    "aladdin.py", "anim.py", "audio.py", "combat.py", "config.py",
    "drawing.py", "entities.py", "levels.py", "menus.py", "player.py",
    "replay_sys.py", "save.py", "sprites.py", "story.py", "themes.py",
]
for name in modules:
    path = ROOT / name
    assert path.exists(), f"Missing module: {name}"
    ast.parse(path.read_text(encoding="utf-8"), filename=name)

local_names = {p.stem for p in ROOT.glob("*.py")}
for name in modules:
    tree = ast.parse((ROOT / name).read_text(encoding="utf-8"), filename=name)
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            if node.module in {"config", "save", "audio", "levels", "entities", "replay_sys", "player", "combat", "anim", "drawing", "menus", "sprites", "story", "themes"}:
                assert node.module in local_names, f"{name}: missing local import {node.module}"

calls = set()
for path in ROOT.glob("*.py"):
    if path.name != "audio.py":
        calls.update(re.findall(r'play\([\'\"]([^\'\"]+)', path.read_text(encoding="utf-8")))
audio_source = (ROOT / "audio.py").read_text(encoding="utf-8")
sound_keys = set(re.findall(r'^[ \t]*[\'\"]([^\'\"]+)[\'\"]\s*:', audio_source, re.M))
missing_sounds = calls - sound_keys
assert not missing_sounds, f"Missing sound definitions: {sorted(missing_sounds)}"

print(f"PASS: {len(modules)} game modules parse; local imports and sound references resolve.")
