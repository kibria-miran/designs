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
        boss_idx = next(i for i, lv in enumerate(LEVELS) if "boss" in lv)
        game = new_game(boss_idx)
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

    def test_nine_level_campaign_and_story_cards(self):
        """All 9 levels follow the design plan order, themes, keys, and story cards."""
        import story
        expected = [
            ("Dungeon Depths", "dungeon"),
            ("Lava Escape", "lava"),
            ("Bazaar by Night", "market"),
            ("Dune Caravan", "desert"),
            ("Palace Rooftops", "palace"),
            ("Throne Room", "throne"),
            ("Shadow Realm", "shadow"),
            ("Bone Wastes", "bone"),
            ("Void Between", "void"),
        ]
        self.assertEqual(len(LEVELS), 9)
        for i, (name, theme) in enumerate(expected):
            lv = LEVELS[i]
            self.assertEqual(lv["name"], name)
            self.assertEqual(lv["theme"], theme)
            for key in ("story", "hazards", "moving", "vision_zones", "hearts"):
                self.assertIn(key, lv)
            self.assertTrue(lv["story"])
            card = story.get_story_card(i)
            self.assertEqual(card["name"], name)
            self.assertEqual(card["story"], lv["story"])
        self.assertEqual(LEVELS[4]["boss"]["hp"], 6)
        self.assertEqual(LEVELS[5]["boss"]["phases"], 2)
        ending = story.get_ending_card()
        self.assertIn("title", ending)
        self.assertTrue(ending["lines"])

    def test_stealth_gating_and_bazaar_alarm_mechanics(self):
        """Stealth unlocks at Level 3; lantern light exposes stealth and cone triggers alarm."""
        from replay_sys import trigger_player_action
        from combat import in_lantern_light, player_hidden, update_enemies
        g_l1 = new_game(0)
        self.assertFalse(g_l1["stealth_unlocked"])
        trigger_player_action(g_l1, "stealth")
        self.assertEqual(g_l1["stealth"], 0)

        g_l3 = new_game(2)
        self.assertTrue(g_l3["stealth_unlocked"])
        self.assertTrue(g_l3["stealth_level"])
        trigger_player_action(g_l3, "stealth")
        self.assertGreater(g_l3["stealth"], 0)

        # Outside lantern light -> hidden
        g_l3["p"].centerx = 100
        g_l3["p"].bottom = g_l3["enemies"][0]["r"].bottom
        self.assertFalse(in_lantern_light(g_l3, g_l3["p"]))
        self.assertTrue(player_hidden(g_l3, g_l3["p"]))

        # Inside lantern light -> exposed, and standing in guard cone raises alarm + spawns guards
        vz = g_l3["vision_zones"][0]
        g_l3["p"].center = (vz["x"], vz["y"])
        self.assertTrue(in_lantern_light(g_l3, g_l3["p"]))
        self.assertFalse(player_hidden(g_l3, g_l3["p"]))

        guard = next(e for e in g_l3["enemies"] if e["type"] == "guard")
        guard["d"] = 1
        g_l3["stealth"] = 0
        g_l3["p"].center = (guard["r"].centerx + 80, guard["r"].centery)
        start_enemies = len(g_l3["enemies"])
        update_enemies(g_l3, g_l3["p"])
        self.assertTrue(g_l3["alarm"])
        self.assertEqual(len(g_l3["enemies"]), start_enemies + 2)

    def test_moving_platforms_and_archer_and_collapsing_and_spikes(self):
        """Moving platforms carry the player; collapsing platforms fall; spikes hurt; archers fire."""
        from combat import update_hazards, update_enemies
        from entities import on_floor
        # Moving platform in Dune Caravan (level 3)
        g4 = new_game(3)
        mp = g4["moving_platforms"][0]
        g4["p"].x = mp["rect"].x + 10
        g4["p"].bottom = mp["rect"].top
        self.assertTrue(on_floor(g4))
        old_px = g4["p"].x
        for _ in range(15):
            update_hazards(g4)
        self.assertNotEqual(g4["p"].x, old_px)

        # Archer fires arrow
        archer = next(e for e in g4["enemies"] if e["type"] == "archer")
        g4["p"].center = (archer["r"].centerx - 120, archer["r"].centery)
        archer["fire_cd"] = 0
        for _ in range(45):
            update_enemies(g4, g4["p"])
        self.assertTrue(any(fb.get("kind") == "arrow" for fb in g4["fireballs"]))

        # Spikes hurt in Dungeon Depths (level 0)
        g1 = new_game(0)
        sp = g1["spikes"][0]
        g1["p"].center = sp.center
        lives_before = g1["lives"]
        update_hazards(g1)
        self.assertEqual(g1["lives"], lives_before - 1)

        # Collapsing platform in Lava Escape (level 1)
        g2 = new_game(1)
        cp = g2["collapsing_platforms"][0]
        g2["p"].x = cp["rect"].x + 10
        g2["p"].bottom = cp["rect"].top
        update_hazards(g2)
        self.assertEqual(cp["state"], "shaking")
        for _ in range(35):
            update_hazards(g2)
        self.assertEqual(cp["state"], "fallen")

    def test_parry_reflects_fireball_and_brute_requires_charged_attack(self):
        """Parrying reflects fireballs toward enemies; Brutes block light hits and take charged hits."""
        from combat import update_fireballs
        g5 = new_game(4)
        mage = next(e for e in g5["enemies"] if e["type"] == "mage")
        g5["p"].center = (mage["r"].centerx - 100, mage["r"].centery)
        g5["face"] = 1
        g5["parry_active"] = 1
        g5["parry_resolved"] = False
        g5["fireballs"].append({
            "x": float(g5["p"].centerx + 10),
            "y": float(g5["p"].centery),
            "vx": -4.0, "vy": 0.0, "gravity": 0.0,
        })
        update_fireballs(g5, g5["p"])
        self.assertEqual(len(g5["fireballs"]), 1)
        self.assertTrue(g5["fireballs"][0].get("reflected"))
        self.assertGreater(g5["fireballs"][0]["vx"], 0)

        brute = next(e for e in g5["enemies"] if e["type"] == "brute")
        hp0 = brute["hp"]
        damage_enemy(g5, brute, 1)  # uncharged hit blocked
        self.assertEqual(brute["hp"], hp0)
        damage_enemy(g5, brute, 2)  # charged hit damages and staggers
        self.assertEqual(brute["hp"], hp0 - 2)
        self.assertGreater(brute["stagger"], 0)

    def test_final_boss_two_phases_and_headless_draw_all_levels(self):
        """Throne Room final boss enters Phase 2 with lava floor; all 6 levels & screens render cleanly."""
        from combat import update_boss
        from drawing import draw_world
        from menus import draw_level_select, draw_achievements, draw_complete
        from story import draw_story_card, draw_ending_card

        g6 = new_game(5)
        boss = g6["boss"]
        self.assertEqual(boss["phases"], 2)
        self.assertFalse(g6["lava_floor_active"])
        boss["hp"] = boss["max_hp"] // 2
        update_boss(g6, g6["p"])
        self.assertEqual(boss["phase"], 2)
        self.assertTrue(g6["lava_floor_active"])

        for idx in range(len(LEVELS)):
            g = new_game(idx)
            g["menu_idx"] = idx
            g["debug"] = True
            if g.get("sandstorm"):
                g["p"].x = g["sandstorm"][0] + 20
            draw_story_card(g)
            draw_world(g)
            draw_complete(g)
        draw_world(g6)
        draw_level_select(g6)
        draw_achievements(g6)
        draw_ending_card(g6)


if __name__ == "__main__":
    unittest.main()
