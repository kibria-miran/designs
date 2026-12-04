# Repair build notes

## Applied in this repair pass

- Added the missing `themes.py` module required by `drawing.py` and `menus.py`.
- Added explicit solid-ground segments to each level. Level 2 now has ground islands separated by lethal lava gaps; the other levels retain continuous ground.
- Updated player and replay floor checks to use the level's ground segments.
- Updated Level 2 rendering so lava pits are not drawn as solid walkable floor.
- Added checkpoint respawning onto a nearby safe platform/ground segment after falling into lava.
- Fixed guard approach direction and stopped guards drifting during telegraph/attack/recovery.
- Centralized successful parry resolution so a parry window can award at most one score bonus; enemy/projectile contacts are resolved once.
- Fixed fireball parry cleanup so a projectile is removed once and cannot remain embedded in the player.
- Fixed boss defeat handling: the boss animation continues updating after HP reaches zero and the boss reward is awarded once.
- Reworked sword input into a hold-to-charge/release-to-attack flow with three damage tiers.
- Added replay seed persistence and seeded level entity creation for more reproducible runs.
- Fixed the completion screen's final-score display so the remaining-life bonus is not added a second time.
- Hardened save migration and changed save writes to an atomic replace.
- Moved optional sprite overrides into the project's `assets/sprites/` directory; user saves/replays remain in the user's home data directory.
- Added dependency metadata, usage instructions, static smoke checks and Pygame regression tests.

## Important limits of this repair build

- The uploaded source set did not contain the original sprite PNGs. Procedural fallback sprites remain, and the `assets/sprites/README.txt` explains the naming convention for adding art.
- The source set did not contain `themes.py`; a generated theme module has been supplied to restore the missing import and provide consistent environment palettes/backgrounds.
- Static checks and Python compilation pass in the build environment. A Pygame runtime/playthrough could not be executed here because Pygame is not installed and package downloads are unavailable in this environment. Install `requirements.txt` and run the runtime regression suite on the target machine before treating this as release-certified.
- The regression tests are in `tests/test_regressions.py` and require Pygame plus a working SDL dummy video/audio driver (the test sets those environment variables automatically).

## Verification performed

- All 14 game modules parse successfully.
- `python -m compileall -q .` passes.
- `python smoke_test.py` passes, including local-module import checks and audio-name checks.
- `python -m unittest discover -s tests -v` was attempted but could not start because this environment does not have the `pygame` package installed.
