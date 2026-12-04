# Aladdin: Tactics of the Desert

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
- K: throw apple
- I: dodge roll
- S: stealth
- Escape: pause
- F1: debug overlay

## Project structure

- `aladdin.py`: application loop and state transitions
- `config.py`: constants, Pygame setup and paths
- `levels.py`: handcrafted level data
- `entities.py`: entity and game-state factories
- `player.py`: player physics and action updates
- `combat.py`: enemy AI, damage, hazards and checkpoints
- `drawing.py`, `menus.py`, `themes.py`: rendering and UI
- `audio.py`, `anim.py`, `sprites.py`: audio, animation and sprite fallback
- `save.py`, `replay_sys.py`: persistence and replay recording

Save data is stored separately in `~/.aladdin_tactics/`; game assets belong in `assets/sprites/`. If no sprite PNGs are supplied, the project uses procedural fallback sprites.

## Notes

The uploaded source did not include original sprite PNGs or a `themes.py`; a generated theme module is included so the project imports and renders its three themes. This is a repair build, not a claim of full release certification. Run the smoke tests and playtest the complete campaign on a machine with Pygame installed.
