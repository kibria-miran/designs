# Desert Rogue: Endless Sands

A 2D Arabian-fantasy action platformer built with Python and Pygame.

## Run

Python 3.10+ is recommended.

```bash
python -m venv .venv
# Linux/macOS
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
python aladdin.py
```

## Controls

- A/D or Left/Right: move
- W/Up/Space: jump
- Hold J, then release: charge and release sword attack
- L: parry
- K: throw apple (unlimited in Endless Run)
- I: dodge roll
- S: stealth
- Escape: pause
- F1: debug overlay

## Endless Run

Endless Run is a one-way chase through procedurally generated ruins:

- You cannot scroll back to areas you have already left behind.
- Diamonds, apples, hearts and kills are now tracked correctly.
- Apples are unlimited, and apple pickups are always plentiful.
- A boss appears every 300 kills, with a barrier that keeps you in the fight.
- The run ends when you defeat **2000 enemies**, then shows your final score,
  bosses defeated and high score.

## Project structure

- `aladdin.py`: application loop and state transitions
- `config.py`: constants, Pygame setup and paths
- `levels.py`: handcrafted level data
- `entities.py`: entity and game-state factories, endless streaming and bosses
- `player.py`: player physics and action updates
- `combat.py`: enemy AI, damage, hazards and checkpoints
- `level_gen.py`: procedural endless chunk generator
- `drawing.py`, `menus.py`, `themes.py`: rendering and UI
- `audio.py`, `anim.py`, `sprites.py`: audio, animation and sprite fallback
- `save.py`, `replay_sys.py`: persistence and replay recording

Save data is stored separately in `~/.aladdin_tactics/`; game assets belong in `assets/sprites/`. If no sprite PNGs are supplied, the project uses procedural fallback sprites.

## Godot 4 port

A Godot 4 version lives alongside the Python version and uses the same six
levels, combat/AI, hazards, bosses, menus, story cards, save data, replays,
sprite sheets and procedural audio.

Run it with Godot 4.4+:

```bash
godot --path .
```

The Godot entry point is `scenes/main.tscn`; all ported logic is under
`scripts/`. Save data is stored in Godot's `user://save.json` and replays in
`user://replays/`, separate from the Python version's save directory.

Controls are unchanged: A/D or arrows move, W/Up/Space jump, hold and release J
for a charged sword attack, L parry, K throw apple, I dodge roll, S stealth,
Esc pause, F1 debug overlay.
