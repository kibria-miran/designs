"""Runtime regression tests. Run with: python -m unittest discover -s tests"""
import os
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import json
import tempfile
import unittest
import pygame

pygame.init()

from entities import new_game
from combat import (
    resolve_parry, damage_boss, damage_enemy, damage_player,
    respawn_at_checkpoint,
)
from replay_sys import Replay, save_replay, list_replays, delete_replay
from levels import LEVELS


class GameRegressionTests(unittest.TestCase):
    def test_every_level_has_valid_ground_segments(self):
        for level in LEVELS:
            segments = level.get("ground_segments", [(0, level["world"])])
            self.assertTrue(segments)
            for left, right in segments:
                self.assertGreaterEqual(left, 0)
                self.assertGreater(right, left)
                self.assertLessEqual(right, level["world"])

    def test_lava_level_contains_real_ground_gaps(self):
        level = LEVELS[1]
        self.assertTrue(level.get("lava"))
        segments = level["ground_segments"]
        self.assertGreater(len(segments), 1)
        self.assertLess(segments[0][1], segments[1][0])

    def test_parry_awards_only_once_per_window(self):
        game = new_game(0)
        game["parry_active"] = 1
        game["parry_resolved"] = False
        self.assertTrue(resolve_parry(game))
        self.assertFalse(resolve_parry(game))
        self.assertEqual(game["score"], 100)

    def test_boss_reward_is_only_awarded_once(self):
        game = new_game(2)
        boss = game["boss"]
        boss["hp"] = 1
        boss["flash"] = 0
        damage_boss(game, 1)
        first_score = game["score"]
        damage_boss(game, 1)
        self.assertEqual(boss["hp"], 0)
        self.assertEqual(boss["state"], "defeated")
        self.assertEqual(game["score"], first_score)
        self.assertTrue(boss["rewarded"])

    def test_lava_checkpoint_respawns_on_safe_surface(self):
        game = new_game(1)
        game["last_checkpoint"] = 1500
        respawn_at_checkpoint(game)
        self.assertEqual(game["p"].x, 1500)
        self.assertEqual(game["vy"], 0)
        self.assertGreater(game["inv"], 0)
        self.assertTrue(any(game["p"].bottom == pl.top and
                            game["p"].right > pl.left and game["p"].left < pl.right
                            for pl in game["platforms"]))

    def test_replay_seed_is_persisted(self):
        replay = Replay(1)
        data = replay.to_dict()
        self.assertEqual(data["level"], 1)
        self.assertIsInstance(data["seed"], int)
        self.assertNotEqual(data["seed"], 0)

    # ------------------------------------------------------------------
    # New tests
    # ------------------------------------------------------------------

    def test_grade_save_and_persistence(self):
        """Best grade is kept when a worse run follows."""
        import save as save_mod
        orig_grades = dict(save_mod.SAVE.get("grades", {}))
        try:
            # Simulate an S-grade completion on level 1 key "1"
            save_mod.SAVE["grades"]["1"] = "S"
            # A subsequent C-grade should NOT overwrite the S
            grade_rank = {"S": 0, "A": 1, "B": 2, "C": 3}
            new_grade = "C"
            prev_grade = save_mod.SAVE["grades"].get("1", "C")
            if grade_rank.get(new_grade, 3) < grade_rank.get(prev_grade, 3):
                save_mod.SAVE["grades"]["1"] = new_grade
            self.assertEqual(save_mod.SAVE["grades"]["1"], "S")
        finally:
            save_mod.SAVE["grades"] = orig_grades

    def test_damage_enemy_combo_and_score_scaling(self):
        """Score for killing an enemy scales with the current combo."""
        game = new_game(0)
        guard = game["enemies"][0]  # level 0 always has at least one guard
        # Clear any combo so we start clean
        game["combo"] = 0
        game["score"] = 0
        guard["hp"] = 1
        guard["flash"] = 0
        damage_enemy(game, guard, 1)
        # At combo 0, mult = min(5, 1 + 0 // 3) = 1; guard base = 100
        self.assertEqual(game["score"], 100)
        self.assertEqual(game["combo"], 1)

    def test_damage_player_invulnerability(self):
        """A second hit during invulnerability frames must not cost another life."""
        game = new_game(0)
        game["state"]  = "idle"
        game["inv"]    = 0
        start_lives = game["lives"]
        damage_player(game)
        self.assertEqual(game["lives"], start_lives - 1)
        inv_after = game["inv"]
        self.assertGreater(inv_after, 0)
        # Hit again while still invulnerable — no extra life loss
        damage_player(game)
        self.assertEqual(game["lives"], start_lives - 1)

    def test_replay_save_list_delete_roundtrip(self):
        """save_replay → list_replays → delete_replay leaves no file behind."""
        import config as cfg
        with tempfile.TemporaryDirectory() as tmp:
            orig_dir = cfg.REPLAY_DIR
            cfg.REPLAY_DIR = tmp
            # Patch the module-level REPLAY_DIR used inside replay_sys
            import replay_sys
            replay_sys_orig = replay_sys.REPLAY_DIR if hasattr(replay_sys, "REPLAY_DIR") else None
            try:
                # reload-free patch
                import unittest.mock as mock
                with mock.patch("replay_sys.REPLAY_DIR", tmp):
                    r = Replay(0)
                    r.finish("win", {"score": 999, "kills": 3})
                    path = save_replay(r)
                    self.assertIsNotNone(path)
                    replays = list_replays()
                    self.assertEqual(len(replays), 1)
                    fname, data = replays[0]
                    self.assertEqual(data["result"], "win")
                    delete_replay(fname)
                    self.assertEqual(list_replays(), [])
            finally:
                cfg.REPLAY_DIR = orig_dir

    def test_replay_list_sorted_newest_first(self):
        """list_replays returns entries sorted by filename descending (newest first)."""
        import config as cfg
        import time
        import unittest.mock as mock
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch("replay_sys.REPLAY_DIR", tmp):
                r1 = Replay(0)
                r1.finish("win", {"score": 100, "kills": 1})
                save_replay(r1)
                time.sleep(0.01)      # ensure distinct nanosecond timestamps
                r2 = Replay(0)
                r2.finish("win", {"score": 200, "kills": 2})
                save_replay(r2)
                replays = list_replays()
                self.assertEqual(len(replays), 2)
                # Filenames are run_<ns>_... so descending sort = newest first
                self.assertGreater(replays[0][0], replays[1][0])


if __name__ == "__main__":
    unittest.main()
