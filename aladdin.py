"""
Desert Rogue: Endless Sands
===========================
Entry point.  Run:  python aladdin.py
"""

import sys
import time
import pygame

from config import clock, FPS, JOYSTICKS, screen, W, H, ENDLESS_KILL_GOAL
from save import SAVE, write_save, unlock_achievement
from audio import play, play_music, apply_volumes, CURRENT_MUSIC
from levels import LEVELS
from entities import (
    new_game, new_endless_game, update_endless_level,
    respawn_at_safe_chunk, save_high_score, finish_endless_run,
    aabb, clamp,
)
from level_gen import generate_run_seed
from replay_sys import INPUT, Replay, save_replay, list_replays, delete_replay, trigger_player_action
from player import update_player
from combat import (
    update_enemies, update_fireballs, update_boss,
    update_hazards, update_checkpoints,
)
from anim import update_effects, spawn_effect
from drawing import draw_world, draw_toast
from menus import (
    draw_menu, draw_level_select, draw_achievements,
    draw_replays, draw_settings, draw_controls,
    draw_pause, draw_complete,
)
from story import draw_story_card, draw_ending_card
from difficulty import calculate_score, get_tier_name


def main():
    g = new_game(0, "title")
    g["menu_idx"]       = 0
    g["pause_idx"]      = 0
    g["settings_idx"]   = 0
    g["settings_return"] = "title"
    g["replay_idx"]     = 0
    g["replay_list"]    = []
    state = "title"
    play_music("menu")

    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            if e.type == pygame.JOYBUTTONDOWN and SAVE.get("use_controller", True):
                btn = e.button
                if state in ("title", "level_select", "controls",
                             "settings", "achievements", "replays",
                             "story", "ending"):
                    if btn == 0:
                        pygame.event.post(pygame.event.Event(
                            pygame.KEYDOWN, key=pygame.K_RETURN))
                    elif btn == 1:
                        pygame.event.post(pygame.event.Event(
                            pygame.KEYDOWN, key=pygame.K_ESCAPE))
                elif state == "play" and btn == 7:
                    pygame.event.post(pygame.event.Event(
                        pygame.KEYDOWN, key=pygame.K_ESCAPE))
                elif state == "paused" and btn in (0, 7):
                    pygame.event.post(pygame.event.Event(
                        pygame.KEYDOWN, key=pygame.K_RETURN))

            if e.type == pygame.KEYDOWN:
                if (e.key == pygame.K_q and state in
                        ("title", "level_select", "controls",
                         "settings", "achievements", "replays")):
                    pygame.quit()
                    sys.exit()

                if e.key == pygame.K_F1 and state == "play":
                    g["debug"] = not g["debug"]
                    play("select")
                    continue

                # Debug key for endless mode: F2 prints chunk count and difficulty
                if e.key == pygame.K_F2 and state == "play" and g.get("endless_mode"):
                    info = g["level_gen"].get_debug_info()
                    print(f"=== Endless Debug Info ===")
                    print(f"Active chunks: {info['chunks']}")
                    print(f"Total width: {info['total_width']}")
                    print(f"Distance: {info['distance']:.0f}")
                    print(f"Difficulty: {info['difficulty']:.2f} ({get_tier_name(info['distance'])})")
                    print(f"Gems: {info['gems']}, Kills: {info['kills']}")
                    print(f"Score: {info['score']}")
                    print(f"Last safe X: {info['last_safe_x']}")
                    play("select")
                    continue

                # ------- TITLE MENU -------
                if state == "title":
                    opts = 9 if SAVE["unlocked"] > 1 else 8
                    if e.key in (pygame.K_UP, pygame.K_w):
                        g["menu_idx"] = (g["menu_idx"] - 1) % opts
                        play("select")
                    elif e.key in (pygame.K_DOWN, pygame.K_s):
                        g["menu_idx"] = (g["menu_idx"] + 1) % opts
                        play("select")
                    elif e.key in (pygame.K_RETURN, pygame.K_SPACE):
                        idx = g["menu_idx"]
                        if SAVE["unlocked"] == 1:
                            idx += 1   # CONTINUE not shown when locked
                        if idx == 0:
                            state = "level_select"
                            g["menu_idx"] = SAVE["unlocked"] - 1
                        elif idx == 1:
                            # New Game starts the campaign from level one without erasing records.
                            replay = Replay(0)
                            g = new_game(0, "play", replay=replay)
                            state = "story"
                            play_music("menu")
                        elif idx == 2:
                            state = "level_select"
                            g["menu_idx"] = 0
                        elif idx == 3:
                            state = "achievements"
                        elif idx == 4:
                            g["replay_list"] = list_replays()
                            g["replay_idx"]  = 0
                            state = "replays"
                        elif idx == 5:
                            state = "controls"
                        elif idx == 6:
                            state = "settings"
                            g["settings_idx"]    = 0
                            g["settings_return"] = "title"
                        elif idx == 7:
                            # Endless Mode (fresh randomized seed each run)
                            seed = generate_run_seed()
                            replay = Replay(0, seed=seed)
                            g = new_endless_game(seed, "play", replay=replay)
                            state = "play"
                            play_music("dungeon", force=True)
                        elif idx == 8:
                            pygame.quit()
                            sys.exit()
                    continue

                # ------- SIMPLE BACK SCREENS -------
                if state in ("controls", "achievements"):
                    if e.key == pygame.K_ESCAPE:
                        state = "title"
                    continue

                # ------- REPLAYS -------
                if state == "replays":
                    replays = g["replay_list"]
                    n = len(replays)
                    if e.key in (pygame.K_UP, pygame.K_w) and n:
                        g["replay_idx"] = (g["replay_idx"] - 1) % n
                        play("select")
                    elif e.key in (pygame.K_DOWN, pygame.K_s) and n:
                        g["replay_idx"] = (g["replay_idx"] + 1) % n
                        play("select")
                    elif e.key == pygame.K_d and n:
                        fname = replays[g["replay_idx"]][0]
                        delete_replay(fname)
                        g["replay_list"] = list_replays()
                        g["replay_idx"]  = max(0, min(g["replay_idx"],
                                                      len(g["replay_list"]) - 1))
                        play("hurt")
                    elif e.key in (pygame.K_RETURN, pygame.K_SPACE) and n:
                        _, data  = replays[g["replay_idx"]]
                        replay   = Replay(data["level"], seed=data.get("seed", 0))
                        replay.events          = data.get("events", [])
                        replay.pose_snapshots  = data.get("snapshots", [])
                        if data.get("endless_mode", False):
                            g = new_endless_game(data.get("seed", 0), "play", replay=replay)
                            state = "play"
                            play_music("dungeon", force=True)
                        else:
                            g = new_game(data["level"], "play", replay=replay)
                            state = "play"
                            play_music(LEVELS[g["level"]]["music"], force=True)
                    elif e.key == pygame.K_ESCAPE:
                        state = "title"
                    continue

                # ------- SETTINGS -------
                if state == "settings":
                    n = 6
                    if e.key in (pygame.K_UP, pygame.K_w):
                        g["settings_idx"] = (g["settings_idx"] - 1) % n
                        play("select")
                    elif e.key in (pygame.K_DOWN, pygame.K_s):
                        g["settings_idx"] = (g["settings_idx"] + 1) % n
                        play("select")
                    elif e.key in (pygame.K_LEFT, pygame.K_a):
                        if g["settings_idx"] < 3:
                            k = ["volume_master", "volume_music", "volume_sfx"][g["settings_idx"]]
                            SAVE[k] = round(max(0.0, SAVE[k] - 0.1), 2)
                            apply_volumes()
                            write_save(SAVE)
                            play("select")
                        elif g["settings_idx"] == 3:
                            SAVE["use_controller"] = not SAVE["use_controller"]
                            write_save(SAVE)
                        elif g["settings_idx"] == 4:
                            SAVE["use_sprites"] = not SAVE["use_sprites"]
                            write_save(SAVE)
                    elif e.key in (pygame.K_RIGHT, pygame.K_d):
                        if g["settings_idx"] < 3:
                            k = ["volume_master", "volume_music", "volume_sfx"][g["settings_idx"]]
                            SAVE[k] = round(min(1.0, SAVE[k] + 0.1), 2)
                            apply_volumes()
                            write_save(SAVE)
                            play("select")
                        elif g["settings_idx"] == 3:
                            SAVE["use_controller"] = not SAVE["use_controller"]
                            write_save(SAVE)
                        elif g["settings_idx"] == 4:
                            SAVE["use_sprites"] = not SAVE["use_sprites"]
                            write_save(SAVE)
                    elif e.key in (pygame.K_RETURN, pygame.K_SPACE):
                        if g["settings_idx"] == 3:
                            SAVE["use_controller"] = not SAVE["use_controller"]
                            write_save(SAVE)
                        elif g["settings_idx"] == 4:
                            SAVE["use_sprites"] = not SAVE["use_sprites"]
                            write_save(SAVE)
                        elif g["settings_idx"] == 5:
                            state = g["settings_return"]
                    elif e.key == pygame.K_ESCAPE:
                        state = g["settings_return"]
                    continue

                # ------- STORY / ENDING CARDS -------
                if state == "story":
                    if e.key in (pygame.K_RETURN, pygame.K_SPACE):
                        g["start_time"] = time.time()
                        state = "play"
                        play_music(LEVELS[g["level"]]["music"], force=True)
                    elif e.key == pygame.K_ESCAPE:
                        state = "title"
                        g["menu_idx"] = 0
                        play_music("menu")
                    continue

                if state == "ending":
                    if e.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_ESCAPE):
                        state = "title"
                        g["menu_idx"] = 0
                        play_music("menu")
                    continue

                # ------- LEVEL SELECT -------
                if state == "level_select":
                    num_levels = len(LEVELS)
                    if e.key in (pygame.K_UP, pygame.K_w):
                        g["menu_idx"] = (g["menu_idx"] - 1) % num_levels
                        play("select")
                    elif e.key in (pygame.K_DOWN, pygame.K_s):
                        g["menu_idx"] = (g["menu_idx"] + 1) % num_levels
                        play("select")
                    elif e.key in (pygame.K_LEFT, pygame.K_a, pygame.K_RIGHT, pygame.K_d):
                        g["menu_idx"] = (g["menu_idx"] + 3) % num_levels
                        play("select")
                    elif e.key in (pygame.K_RETURN, pygame.K_SPACE):
                        if g["menu_idx"] + 1 <= SAVE["unlocked"]:
                            replay = Replay(g["menu_idx"])
                            g = new_game(g["menu_idx"], "play", replay=replay)
                            state = "story"
                            play_music("menu")
                    elif e.key == pygame.K_ESCAPE:
                        state = "title"
                        g["menu_idx"] = 0
                    continue

                # ------- PAUSE -------
                if state == "paused":
                    if e.key in (pygame.K_UP, pygame.K_w):
                        g["pause_idx"] = (g["pause_idx"] - 1) % 4
                        play("select")
                    elif e.key in (pygame.K_DOWN, pygame.K_s):
                        g["pause_idx"] = (g["pause_idx"] + 1) % 4
                        play("select")
                    elif e.key in (pygame.K_RETURN, pygame.K_SPACE):
                        if g["pause_idx"] == 0:
                            state = "play"
                        elif g["pause_idx"] == 1:
                            if g.get("endless_mode"):
                                import random
                                seed = random.randint(0, 2**31 - 1)
                                rp = Replay(0, seed=seed) if not g["replay_mode"] else None
                                g = new_endless_game(seed, "play", replay=rp)
                                play_music("dungeon", force=True)
                            else:
                                rp = Replay(g["level"]) if not g["replay_mode"] else None
                                g  = new_game(g["level"], "play", replay=rp)
                                play_music(LEVELS[g["level"]]["music"], force=True)
                            state = "play"
                        elif g["pause_idx"] == 2:
                            state = "settings"
                            g["settings_idx"]    = 0
                            g["settings_return"] = "paused"
                        else:
                            state = "title"
                            g["menu_idx"] = 0
                            play_music("menu")
                    elif e.key == pygame.K_ESCAPE:
                        state = "play"
                    continue

                # ------- COMPLETE SCREEN -------
                if state == "complete":
                    if g.get("endless_mode"):
                        if e.key in (pygame.K_r, pygame.K_RETURN):
                            import random
                            seed = random.randint(0, 2**31 - 1)
                            g = new_endless_game(seed, "play",
                                                 replay=Replay(0, seed=seed))
                            state = "play"
                        elif e.key == pygame.K_ESCAPE:
                            state = "title"
                            g["menu_idx"] = 0
                            play_music("menu")
                        continue
                    if e.key == pygame.K_r:
                        rp = Replay(g["level"])
                        g  = new_game(g["level"], "play", replay=rp)
                        state = "play"
                        play_music(LEVELS[g["level"]]["music"], force=True)
                    elif e.key == pygame.K_RETURN and g["state_name"] == "win":
                        if g["level"] + 1 < len(LEVELS):
                            rp = Replay(g["level"] + 1)
                            g  = new_game(g["level"] + 1, "play", replay=rp)
                            state = "story"
                            play_music("menu")
                        else:
                            state = "ending"
                            play_music("menu")
                    elif e.key == pygame.K_ESCAPE:
                        state = "title"
                        g["menu_idx"] = 0
                        play_music("menu")
                    continue

                # ------- PLAY -------
                if state == "play":
                    if e.key == pygame.K_ESCAPE:
                        state = "paused"
                        g["pause_idx"] = 0
                        continue
                    if g["replay_mode"]:
                        continue
                    if e.key in (pygame.K_w, pygame.K_UP, pygame.K_SPACE):
                        trigger_player_action(g, "jump")
                    elif e.key == pygame.K_j:
                        trigger_player_action(g, "sword")
                    elif e.key == pygame.K_l:
                        trigger_player_action(g, "parry")
                    elif e.key == pygame.K_k:
                        trigger_player_action(g, "apple")
                    elif e.key == pygame.K_i:
                        trigger_player_action(g, "roll")
                    elif e.key == pygame.K_s:
                        trigger_player_action(g, "stealth")
                    continue

            if e.type == pygame.KEYUP and state == "play":
                if e.key == pygame.K_j and g["charging"]:
                    trigger_player_action(g, "release_charge")
                    if g.get("replay") and not g.get("replay_mode"):
                        g["replay"].record_action("release_charge")

        # -----------------------------------------------------------------------
        # UPDATE
        # -----------------------------------------------------------------------
        if state == "play":
            keys_pressed = pygame.key.get_pressed()
            if g["replay_mode"]:
                INPUT.reset()
            else:
                INPUT.refresh(keys_pressed)
                # Hold K to continuously throw apples until released.
                # Cooldown is ~0.33 s between throws (20 frames @ 60 FPS).
                if keys_pressed[pygame.K_k]:
                    g["apple_hold_t"] = g.get("apple_hold_t", 0) + 1
                    if g["apple_hold_t"] == 1 or g["apple_hold_t"] % 20 == 0:
                        px = g["p"].centerx + g["face"] * 18
                        py = g["p"].centery - 4
                        g["shots"].append([px, py, g["face"] * 7.0, -0.8])
                        play("throw")
                else:
                    g["apple_hold_t"] = 0

                # Hold L to raise shield guard / resist damage
                g["shield_guard"] = bool(keys_pressed[pygame.K_l])

            update_player(g)
            update_enemies(g, g["p"])
            update_fireballs(g, g["p"])
            update_boss(g, g["p"])
            update_hazards(g)
            update_checkpoints(g)
            update_effects(g)
            g["elapsed"] = time.time() - g["start_time"]

            # Switch to boss music when close enough, and restore level music after defeat
            from audio import CURRENT_MUSIC as _cm
            if g["boss"]:
                if g["boss"]["hp"] > 0 and g["p"].x > g["boss"]["r"].x - 500:
                    if _cm != "boss":
                        play_music("boss")
                elif g["boss"]["hp"] <= 0 and _cm == "boss":
                    play_music(LEVELS[g["level"]]["music"])

            # Gem pickups
            for gm in g["gems"][:]:
                if aabb(g["p"], gm):
                    g["gems"].remove(gm)
                    g["score"]          += 25
                    g["gems_collected"] += 1
                    if g.get("endless_mode") and g.get("level_gen"):
                        g["level_gen"].add_gem()
                    spawn_effect(g, "pickup", gm.centerx, gm.centery, life=25)
                    play("gem")

            # Apple pickups
            for ap in g["apples_map"][:]:
                if aabb(g["p"], ap):
                    g["apples_map"].remove(ap)
                    g["apples"] += 3
                    g["score"]  += 25
                    spawn_effect(g, "pickup", ap.centerx, ap.centery, life=25)
                    play("apple")

            # Heart pickups
            for hp in g["hearts"][:]:
                if aabb(g["p"], hp):
                    g["hearts"].remove(hp)
                    if g["lives"] < 5:
                        g["lives"] += 1
                    else:
                        g["score"] += 200
                    spawn_effect(g, "pickup", hp.centerx, hp.centery, life=30)
                    play("perfect")

            # Update endless level generation
            if g.get("endless_mode"):
                update_endless_level(g)
                # Update score from distance/gems/kills
                g["score"] = g["level_gen"].calculate_score(
                    g["gems_collected"], g["kills"])

                # The run is cleared at the kill goal.
                if g["kills"] >= ENDLESS_KILL_GOAL and not g.get("endless_finished"):
                    finish_endless_run(g)
                    state = "complete"
                    g["victory_t"] = 0
                    play("victory_jingle")

            # Death
            if g["lives"] <= 0:
                if g.get("endless_mode"):
                    # Respawn at last safe chunk instead of game over
                    respawn_at_safe_chunk(g)
                    g["lives"] = 3          # fresh buffer for the next stretch
                    save_high_score(g)
                else:
                    g["state_name"] = "dead"
                    if g["replay"] and not g["replay_mode"]:
                        g["replay"].finish("dead", {"score": g["score"], "kills": g["kills"]})
                        save_replay(g["replay"])
                    state = "complete"
                    g["defeat_t"] = 0
                    write_save(SAVE)
                    play("defeat_sting")

            # Level exit (only for non-endless modes)
            elif not g.get("endless_mode") and g["p"].x >= g["exit_x"]:
                if g["boss"] is None or g["boss"]["hp"] <= 0:
                    g["score"]     += g["lives"] * 300
                    if g.get("stealth_level") and not g.get("alarm"):
                        g["score"] += 1000
                        g["stealth_bonus"] = True
                        unlock_achievement("stealth_bazaar")
                    g["state_name"] = "win"
                    if g["replay"] and not g["replay_mode"]:
                        g["replay"].finish("win", {
                            "score":  g["score"],
                            "kills":  g["kills"],
                            "gems":   g["gems_collected"],
                            "damage": g["damage_taken"],
                        })
                        save_replay(g["replay"])
                    state = "complete"
                    g["victory_t"] = 0
                    lvl_key = str(g["level"] + 1)
                    grade = ("S" if g["damage_taken"] == 0
                             else ("A" if g["damage_taken"] < 2
                                   else ("B" if g["damage_taken"] < 4 else "C")))
                    prev_grade = SAVE["grades"].get(lvl_key)
                    grade_rank = {"C": 1, "B": 2, "A": 3, "S": 4}
                    if prev_grade is None or grade_rank.get(grade, 0) > grade_rank.get(prev_grade, 0):
                        SAVE["grades"][lvl_key] = grade
                    SAVE["completed"] = list(set(SAVE["completed"] + [g["level"] + 1]))
                    prev = SAVE["best_score"].get(lvl_key, 0)
                    SAVE["best_score"][lvl_key] = max(prev, g["score"])
                    SAVE["best_combo"] = max(SAVE["best_combo"], g["best_combo"])
                    prev_t = SAVE["best_times"].get(lvl_key, 99999)
                    if g["elapsed"] < prev_t:
                        SAVE["best_times"][lvl_key] = round(g["elapsed"], 2)
                    if g["level"] + 2 > SAVE["unlocked"] and g["level"] + 2 <= len(LEVELS):
                        SAVE["unlocked"] = g["level"] + 2
                    # Achievements
                    if g["damage_taken"] == 0:
                        if g["level"] == 0:   unlock_achievement("no_damage_l1")
                        elif g["level"] == 1: unlock_achievement("no_damage_l2")
                        elif g["level"] == 2: unlock_achievement("no_damage_l3")
                    if g["gems_collected"] == g["gems_total"]:
                        if g["level"] == 0:   unlock_achievement("all_gems_l1")
                        elif g["level"] == 1: unlock_achievement("all_gems_l2")
                        elif g["level"] == 2: unlock_achievement("all_gems_l3")
                    if g["best_combo"] >= 5:
                        unlock_achievement("combo_x5")
                    if (g["boss_flawless"]
                            and g["boss"] and g["boss"]["hp"] <= 0):
                        unlock_achievement("boss_flawless")
                    if g["level"] == 0 and g["elapsed"] < 60:
                        unlock_achievement("speedrun_l1")
                    if g["level"] == 2 and g["elapsed"] < 120:
                        unlock_achievement("speedrun_l3")
                    if g["level"] == len(LEVELS) - 1:
                        unlock_achievement("champion")
                    write_save(SAVE)
                    play("victory_jingle")

        elif state == "complete":
            g["tick"] += 1
            if g["state_name"] == "win":
                g["victory_t"] += 1
            else:
                g["defeat_t"] += 1
        else:
            g["tick"] += 1

        # -----------------------------------------------------------------------
        # DRAW
        # -----------------------------------------------------------------------
        if state == "title":
            draw_menu(g)
        elif state == "level_select":
            draw_level_select(g)
        elif state == "achievements":
            draw_achievements(g)
        elif state == "replays":
            draw_replays(g)
        elif state == "controls":
            draw_controls()
        elif state == "settings":
            draw_settings(g)
        elif state == "story":
            draw_story_card(g)
        elif state == "ending":
            draw_ending_card(g)
        elif state == "play":
            draw_world(g)
        elif state == "paused":
            draw_world(g)
            draw_pause(g)
        elif state == "complete":
            draw_world(g, hud=False)
            draw_complete(g)

        draw_toast()
        pygame.display.flip()
        clock.tick(FPS)


if __name__ == "__main__":
    main()
