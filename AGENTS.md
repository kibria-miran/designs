# AGENTS.md — Desert Rogue: Endless Sands

2D Arabian-fantasy action platformer in Python + Pygame. A Godot 4 port lives alongside it (`scenes/`, `scripts/`) sharing levels, combat/AI, hazards, bosses, menus, story cards, save data, replays, sprite sheets and procedural audio.

## Essential commands

**Run the game (Python version)**
```bash
python aladdin.py
# or
./run_game.sh        # Linux/macOS
# or
run_game.bat         # Windows
```
Python 3.10+ recommended. `requirements.txt` pins only `pygame>=2.5.0,<3.0`. The launchers install it automatically if missing. A `.venv/` exists at the repo root.

**Tests**
```bash
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy python -m unittest discover -s tests
```
Test file: `tests/test_regressions.py` (16 tests). The dummy SDL drivers are required for headless/CI runs — without them `pygame.init()` tries to open a display/audio device and may fail.

**Static checks (no pygame required)**
```bash
python smoke_test.py
```
Parses every game module with `ast`, verifies local imports resolve, and asserts every `play("...")` call site has a matching sound definition in `audio.py`. Run this after touching `audio.py` or any module that calls `play(...)`.

**Godot port**
```bash
godot --path .
```
Entry point: `scenes/main.tscn`; ported logic under `scripts/`. Godot 4.4+.

There is no Makefile, CI config, linter, or formatter in the repo.

## Code organization

All Python modules live at the repo root; tests under `tests/`. There is no `src/` or package layout — modules import each other by bare module name (`from config import ...`), so run from the repo root.

| Module | Responsibility |
|--------|----------------|
| `aladdin.py` | Entry point + main loop. State machine over `title`, `level_select`, `controls`, `settings`, `achievements`, `replays`, `story`, `play`, `paused`, `complete`, `ending`. Each frame: event handling → update → draw → `clock.tick(FPS)`. |
| `config.py` | Constants, pygame init, globals. Sets `screen`, `clock`, fonts, `JOYSTICKS`, `W=960`, `H=540`, `GROUND=460`, `FPS=60`, physics constants, enemy HP, colours. Save paths: `~/.aladdin_tactics/` (`save.json`, `replays/`). Asset dir: `assets/sprites/`. |
| `entities.py` | Game-state factories: `new_game(level, state_name)`, `new_endless_game(seed, ...)`, endless chunk streaming, bosses, helpers `aabb()`, `clamp()`, `on_floor()`. |
| `player.py` | Player physics and action updates (`update_player(g)`). |
| `combat.py` | Enemy AI, damage, hazards, checkpoints (`update_enemies`, `update_fireballs`, `update_boss`, `update_hazards`, `update_checkpoints`). |
| `level_gen.py` | Procedural endless chunk generator (`generate_run_seed`, `update_endless_level`). |
| `levels.py` | Handcrafted level data: 9 levels (`LEVELS` list), each with name/theme/story/hazards/ground segments, etc. |
| `drawing.py` | World rendering (`draw_world(g)`), HUD, `draw_toast()`. |
| `menus.py` | All menu screens: `draw_menu`, `draw_level_select`, `draw_achievements`, `draw_replays`, `draw_settings`, `draw_controls`, `draw_pause`, `draw_complete`. |
| `themes.py` | Visual themes per level biome. |
| `audio.py` | Sound/music playback: `play(name)`, `play_music(name)`, `apply_volumes()`. Sound keys are dict keys; see gotchas below. |
| `anim.py` | Particle effects: `update_effects(g)`, `spawn_effect(...)`. |
| `sprites.py` | Sprite loading with procedural fallback sprites when no PNGs supplied. |
| `story.py` | Story cards (`get_story_card(i)`) and ending card. |
| `difficulty.py` | Endless difficulty tiers, score calculation, `get_tier_name(distance)`. |
| `save.py` | Persistence: `load_save()`, `write_save(data)` (atomic via tempfile + `os.replace`), `SAVE` module-level singleton, `unlock_achievement(key)`, `ACHIEVEMENTS`, `TOAST`. |
| `replay_sys.py` | Input abstraction (`Input`), replay recording/playback (`Replay`), `save_replay`, `list_replays`, `delete_replay`, `trigger_player_action(g, action)`. Defines a local `_on_floor` to avoid a circular import with `entities.py`. |

**Game state** is a single dict conventionally named `g`, passed to nearly every update/draw function. Player rect is `g["p"]`, facing direction `g["face"]` (±1). Module-level singletons: `SAVE` (save.py), `INPUT` (replay_sys.py).

**States & transitions** are driven in `aladdin.py`'s event loop. Notable: `F1` toggles debug overlay in play; `F2` prints endless debug info; Escape pauses; `q` quits from menus.

## Save / data locations

- Python version: `~/.aladdin_tactics/save.json` and `~/.aladdin_tactics/replays/` (separate from Godot port's `user://`).
- Save format is JSON, version 5, written atomically (temp file + `os.replace`), keys sorted, indented.
- Replay files: `run_<ns>_<...>.json`, listed newest-first by filename.
- No sprite PNGs required: `sprites.py` draws procedural fallback sprites; gated by `SAVE["use_sprites"]`.

## Naming & style conventions

- Modules: `snake_case.py`. Constants in `config.py`: `UPPER_SNAKE`.
- Game state dict: `g`; player rect: `p`; face: `face` (±1).
- Sound/music names are string keys passed to `play("name")` / `play_music("name")` (e.g. `"select"`, `"hurt"`, `"gem"`, `"victory_jingle"`, `"menu"`, `"dungeon"`, `"boss"`).
- Godot GD scripts mirror Python modules (`anim.gd`, `combat.gd`, `player.gd`, `renderer.gd`, etc.) under `scripts/`.

## Testing approach & patterns

- `unittest`-style classes in `tests/test_regressions.py`.
- Tests construct real game states via `new_game(level)` from `entities`, then call update functions directly and assert on `g` dict fields — no display needed thanks to dummy SDL drivers.
- Several tests patch `config.REPLAY_DIR` / `replay_sys.REPLAY_DIR` with `unittest.mock` and a `tempfile.TemporaryDirectory` so replay I/O never touches `~/.aladdin_tactics/`.
- `smoke_test.py` runs without pygame (pure `ast` + regex checks).
- Add new tests as methods in `GameRegressionTests`; keep them headless-safe.

## Gotchas / non-obvious patterns

1. **Sound definitions**: `audio.py` defines sounds as dict keys. `smoke_test.py` fails if any module calls `play("name")` for a `name` missing from `audio.py`. Always update both together.
2. **Circular import**: `replay_sys.py` cannot import `entities.on_floor` (circular), so it defines its own local `_on_floor`. If you need floor logic in `replay_sys.py`, extend the local helper, not the import.
3. **State dict is not a class**: `g` is a plain dict with string keys. New fields are added ad hoc (e.g. `g["debug"]`, `g["apple_hold_t"]`). There is no schema — grep for the key name to find all readers/writers.
4. **Music switching**: in `aladdin.py` play-loop, boss music fades in when the player approaches the boss and restores level music after defeat, gated on `CURRENT_MUSIC` from `audio.py` (avoids restarting the same track).
5. **Apple throw**: holding `K` auto-fires every 20 frames (~0.33s at 60 FPS); `g["apple_hold_t"]` tracks the hold timer.
6. **Parry/brute**: uncharged sword hits are blocked by brutes; only charged hits (`damage_enemy` with charge ≥ threshold) damage/stagger them. Parry has a one-resolution-per-window guard (`parry_resolved`).
7. **Stealth**: unlocked at Level 3 (Bazaar). Standing in a guard's lantern/cone raises `g["alarm"]` and spawns extra guards.
8. **Endless mode**: procedural chunks stream in; camera follows player both forward and backward (no lower clamp on `cam_x`). Run clears at `ENDLESS_KILL_GOAL` (2000 kills); death respawns at the last safe chunk with a fresh 3-life buffer instead of game over. Boss every 300 kills. Endless replays store `endless_mode` flag and are restored via `new_endless_game()`.
9. **Grades**: level grades (`S`/`A`/`B`/`C`) stored in `SAVE["grades"]`; only upgraded, never downgraded by a worse run (see `test_grade_save_and_persistence`).
10. **Joystick**: `JOYSTICKS` populated at import time in `config.py`; controller use is toggled by `SAVE["use_controller"]`. Menu buttons are mapped to synthetic `KEYDOWN` events posted into the queue.
11. **Godot port saves separately**: Godot uses `user://save.json` and `user://replays/` — do not conflate with the Python `~/.aladdin_tactics/` paths.
12. **`combat.py` and `drawing.py` are large** (~90KB and ~53KB). Prefer targeted reads (`view` with offset) over reading whole files.

## How components fit together (data/control flow)

1. `aladdin.py:main()` builds `g = new_game(0, "title")`, enters the `while True` loop.
2. Events map keys → `trigger_player_action(g, action)` (jump/sword/parry/apple/roll/stealth) or state transitions.
3. In `play` state each frame: `update_player` → `update_enemies` → `update_fireballs` → `update_boss` → `update_hazards` → `update_checkpoints` → `update_effects`, plus gem/apple/heart pickup logic and endless-level updates.
4. Draw branch selected by `state`; always ends with `draw_toast()`, `pygame.display.flip()`, `clock.tick(FPS)`.
5. On level completion/win or death, `replay.finish(...)` + `save_replay(...)`, `write_save(SAVE)`, unlock achievements, then `state = "complete"`.
6. Audio persists across states via `play_music(name, force=True)` keyed on `CURRENT_MUSIC`; save data is flushed to `~/.aladdin_tactics/` on state changes that matter.

## When in doubt

- Grep for a function name across `*.py` — modules are small and imports are bare, so references are easy to trace.
- `config.py` is the single source of truth for physics/timing constants; tune there, not in update functions.
- Run `python smoke_test.py` after changing any module that calls `play(...)` or after adding/removing modules listed in `smoke_test.py`.