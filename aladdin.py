"""
Aladdin: Tactics of the Desert
===============================
Entry point.  Run:  python aladdin.py
"""

import sys
import time
import pygame

from config import clock, FPS, JOYSTICKS, screen, W, H
from save import SAVE, write_save, unlock_achievement
from audio import play, play_music, apply_volumes, CURRENT_MUSIC
from levels import LEVELS
from entities import new_game, aabb, clamp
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
                             "settings", "achievements", "replays"):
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

                # ------- TITLE MENU -------
                if state == "title":
                    opts = 8 if SAVE["unlocked"] > 1 else 7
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
                            state = "play"
                            play_music(LEVELS[0]["music"], force=True)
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

                # ------- LEVEL SELECT -------
                if state == "level_select":
                    if e.key in (pygame.K_UP, pygame.K_w):
                        g["menu_idx"] = (g["menu_idx"] - 1) % 3
                        play("select")
                    elif e.key in (pygame.K_DOWN, pygame.K_s):
                        g["menu_idx"] = (g["menu_idx"] + 1) % 3
                        play("select")
                    elif e.key in (pygame.K_RETURN, pygame.K_SPACE):
                        if g["menu_idx"] + 1 <= SAVE["unlocked"]:
                            replay = Replay(g["menu_idx"])
                            g = new_game(g["menu_idx"], "play", replay=replay)
                            state = "play"
                            play_music(LEVELS[g["level"]]["music"], force=True)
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
                            rp = Replay(g["level"]) if not g["replay_mode"] else None
                            g  = new_game(g["level"], "play", replay=rp)
                            state = "play"
                            play_music(LEVELS[g["level"]]["music"], force=True)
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
                    if e.key == pygame.K_r:
                        rp = Replay(g["level"])
                        g  = new_game(g["level"], "play", replay=rp)
                        state = "play"
                        play_music(LEVELS[g["level"]]["music"], force=True)
                    elif e.key == pygame.K_RETURN and g["state_name"] == "win":
                        if g["level"] + 1 < 3:
                            rp = Replay(g["level"] + 1)
                            g  = new_game(g["level"] + 1, "play", replay=rp)
                            state = "play"
                            play_music(LEVELS[g["level"]]["music"], force=True)
                        else:
                            state = "title"
                            g["menu_idx"] = 0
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
            if g["replay_mode"]:
                INPUT.reset()
            else:
                INPUT.refresh(pygame.key.get_pressed())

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

            # Death
            if g["lives"] <= 0:
                g["state_name"] = "dead"
                if g["replay"] and not g["replay_mode"]:
                    g["replay"].finish("dead", {"score": g["score"], "kills": g["kills"]})
                    save_replay(g["replay"])
                state = "complete"
                g["defeat_t"] = 0
                write_save(SAVE)
                play("defeat_sting")

            # Level exit
            elif g["p"].x >= g["exit_x"]:
                if g["boss"] is None or g["boss"]["hp"] <= 0:
                    g["score"]     += g["lives"] * 300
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
                    if g["level"] + 2 > SAVE["unlocked"] and g["level"] + 2 <= 3:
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
                    if (g["level"] == 2 and g["boss_flawless"]
                            and g["boss"] and g["boss"]["hp"] <= 0):
                        unlock_achievement("boss_flawless")
                    if g["level"] == 0 and g["elapsed"] < 60:
                        unlock_achievement("speedrun_l1")
                    if g["level"] == 2 and g["elapsed"] < 120:
                        unlock_achievement("speedrun_l3")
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
        elif state == "play":
            draw_world(g)
        elif state == "paused":
            draw_world(g)
            draw_pause(g)
        elif state == "complete":
            draw_world(g)
            draw_complete(g)

        draw_toast()
        pygame.display.flip()
        clock.tick(FPS)


if __name__ == "__main__":
    main()
