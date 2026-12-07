"""
menus.py — All menu/overlay draw functions.
"""

import os
import math
import pygame

from config import (
    screen, W, H, DARK, GOLD, RED, GREEN, BLUE, WHITE,
    font, small, tiny, big, huge, ASSET_DIR, ENDLESS_KILL_GOAL,
)
from save import SAVE, ACHIEVEMENTS, TOAST
from drawing import draw_toast
from themes import THEMES
from levels import LEVELS

_TITLE_BG = None
_TITLE_BG_TRIED = False


def _get_title_bg():
    """Load, scale, and softly darken the title backdrop artwork if present."""
    global _TITLE_BG, _TITLE_BG_TRIED
    if not _TITLE_BG_TRIED:
        _TITLE_BG_TRIED = True
        path = os.path.join(ASSET_DIR, "title_art.png")
        if os.path.exists(path):
            try:
                img = pygame.image.load(path).convert()
                if img.get_size() != (W, H):
                    img = pygame.transform.smoothscale(img, (W, H))
                shade = pygame.Surface((W, H), pygame.SRCALPHA)
                shade.fill((10, 8, 24, 115))
                img.blit(shade, (0, 0))
                _TITLE_BG = img
            except Exception:
                _TITLE_BG = None
    return _TITLE_BG


def _draw_shadow_text(surf, text, fnt, color, center, offset=(2, 3)):
    """Render centered text with a soft dark drop shadow for readability."""
    shadow = fnt.render(text, True, (8, 6, 18))
    surf.blit(shadow, shadow.get_rect(center=(center[0] + offset[0], center[1] + offset[1])))
    fg = fnt.render(text, True, color)
    surf.blit(fg, fg.get_rect(center=center))


def draw_menu(g):
    bg = _get_title_bg()
    if bg is not None:
        screen.blit(bg, (0, 0))
    else:
        screen.fill(DARK)
        for i in range(40):
            x = (i * 57 + g["tick"]) % W
            y = (i * 41 + g["tick"] * 2) % H
            pygame.draw.circle(screen, (40 + i % 30, 30, 80), (x, y), 2)

    _draw_shadow_text(screen, "DESERT ROGUE", huge, GOLD, (W // 2, 88), offset=(3, 4))
    _draw_shadow_text(screen, "ENDLESS SANDS", big, WHITE, (W // 2, 148), offset=(2, 3))

    if SAVE["unlocked"] > 1:
        opts = ["CONTINUE", "NEW GAME", "LEVEL SELECT", "ACHIEVEMENTS",
                "REPLAYS", "CONTROLS", "SETTINGS", "ENDLESS RUN", "QUIT"]
    else:
        opts = ["NEW GAME", "LEVEL SELECT", "ACHIEVEMENTS",
                "REPLAYS", "CONTROLS", "SETTINGS", "ENDLESS RUN", "QUIT"]

    panel_h = len(opts) * 35 + 18
    panel_y = 186
    panel = pygame.Surface((400, panel_h), pygame.SRCALPHA)
    pygame.draw.rect(panel, (12, 10, 28, 165), (0, 0, 400, panel_h), border_radius=10)
    pygame.draw.rect(panel, (240, 200, 100, 90), (0, 0, 400, panel_h), 1, border_radius=10)
    screen.blit(panel, (W // 2 - 200, panel_y))

    for i, opt in enumerate(opts):
        sel = i == g["menu_idx"]
        col = GOLD if sel else (225, 225, 235)
        y   = 210 + i * 35
        if sel:
            pygame.draw.rect(screen, (60, 40, 100), (W // 2 - 180, y - 16, 360, 32), border_radius=6)
            pygame.draw.rect(screen, GOLD,           (W // 2 - 180, y - 16, 360, 32), 2, border_radius=6)
        _draw_shadow_text(screen, opt, font, col, (W // 2, y), offset=(1, 2))

    _draw_shadow_text(
        screen,
        "Arrows/Stick to move   Enter/A to select   Q quit",
        small,
        (210, 210, 225),
        (W // 2, H - 24),
        offset=(1, 1),
    )


def draw_level_select(g):
    screen.fill(DARK)
    t = big.render("SELECT LEVEL", True, GOLD)
    screen.blit(t, t.get_rect(center=(W // 2, 52)))

    grade_cols = {"S": GOLD, "A": GREEN, "B": BLUE, "C": (200, 200, 210)}
    for i, lv in enumerate(LEVELS):
        col_idx  = i // 3
        row_idx  = i % 3
        card_x   = 55 + col_idx * 445
        card_y   = 105 + row_idx * 116
        unlocked = i + 1 <= SAVE["unlocked"]
        th       = THEMES[lv["theme"]]
        card     = pygame.Rect(card_x, card_y, 405, 96)
        pygame.draw.rect(screen, th["brick"],    card, border_radius=6)
        pygame.draw.rect(screen, th["platform"], card, 3, border_radius=6)
        col = GOLD if unlocked else (110, 110, 120)
        tt  = font.render(f"{i + 1}. {lv['name']}", True, col)
        screen.blit(tt, (card.x + 16, card.y + 14))
        lvl_key   = str(i + 1)
        best      = SAVE["best_score"].get(lvl_key, 0)
        best_time = SAVE["best_times"].get(lvl_key, 0)
        time_str  = f"  BEST: {best_time:.1f}s" if best_time > 0 else ""
        st = small.render(
            f"{'BEST: ' + str(best) if unlocked else 'LOCKED'}{time_str}",
            True, (210, 210, 220))
        screen.blit(st, (card.x + 16, card.y + 52))

        grade = SAVE.get("grades", {}).get(lvl_key)
        if unlocked and grade:
            badge = pygame.Rect(card.right - 60, card.y + 24, 44, 44)
            gcol  = grade_cols.get(grade, WHITE)
            pygame.draw.rect(screen, (18, 14, 40), badge, border_radius=6)
            pygame.draw.rect(screen, gcol, badge, 2, border_radius=6)
            gt = font.render(grade, True, gcol)
            screen.blit(gt, gt.get_rect(center=badge.center))

        if i == g.get("menu_idx", 0):
            pygame.draw.rect(screen, GOLD, card, 3, border_radius=6)

    sub = small.render("Arrows to move   Enter to play   Esc to back", True, (180, 180, 200))
    screen.blit(sub, sub.get_rect(center=(W // 2, H - 30)))


def draw_achievements(g):
    screen.fill(DARK)
    t = big.render("ACHIEVEMENTS", True, GOLD)
    screen.blit(t, t.get_rect(center=(W // 2, 50)))

    keys = list(ACHIEVEMENTS.keys())
    per_col = (len(keys) + 1) // 2
    for i, key in enumerate(keys):
        name, desc = ACHIEVEMENTS[key]
        unlocked   = key in SAVE["achievements"]
        col_idx = i // per_col
        row_idx = i % per_col
        x0  = 50 + col_idx * 455
        y   = 112 + row_idx * 50
        col = GOLD if unlocked else (100, 100, 100)
        screen.blit(font.render("★" if unlocked else "☆", True, col), (x0, y - 4))
        screen.blit(small.render(name, True, col),              (x0 + 34, y - 6))
        screen.blit(tiny.render(desc,  True, (160, 160, 180)),  (x0 + 34, y + 14))

    sub = small.render("Esc to back", True, (180, 180, 200))
    screen.blit(sub, sub.get_rect(center=(W // 2, H - 30)))


def draw_replays(g):
    screen.fill(DARK)
    t = big.render("REPLAYS", True, GOLD)
    screen.blit(t, t.get_rect(center=(W // 2, 50)))

    replays = g["replay_list"]
    if not replays:
        msg = font.render("No replays yet. Finish a level to record one!", True, (200, 200, 200))
        screen.blit(msg, msg.get_rect(center=(W // 2, H // 2)))
    else:
        for i, (_, data) in enumerate(replays[:10]):
            y   = 110 + i * 36
            sel = i == g["replay_idx"]
            if sel:
                pygame.draw.rect(screen, (60, 40, 100),  (60, y - 18, W - 120, 34))
                pygame.draw.rect(screen, GOLD,            (60, y - 18, W - 120, 34), 2)
            lv  = data.get("level", 0) + 1
            dur = data.get("duration", 0)
            res = data.get("result", "?")
            res_col = GREEN if res == "win" else RED
            screen.blit(small.render(
                f"L{lv}  {data.get('date', '')}  {dur:.2f}s  {res.upper()}",
                True, res_col), (80, y - 8))
            stats = data.get("stats", {})
            screen.blit(tiny.render(
                f"Score {stats.get('score', 0)}  Kills {stats.get('kills', 0)}",
                True, (200, 200, 200)), (80, y + 8))

    sub = small.render("Arrows select   Enter play   D delete   Esc back", True, (180, 180, 200))
    screen.blit(sub, sub.get_rect(center=(W // 2, H - 30)))


def draw_settings(g):
    screen.fill(DARK)
    t = big.render("SETTINGS", True, GOLD)
    screen.blit(t, t.get_rect(center=(W // 2, 80)))

    labels = ["Master Volume", "Music Volume", "SFX Volume",
              "Use Controller", "Use Sprites", "Back"]
    keys   = ["volume_master", "volume_music", "volume_sfx",
              "use_controller", "use_sprites"]

    for i, label in enumerate(labels):
        y   = 170 + i * 50
        sel = i == g["settings_idx"]
        if sel:
            pygame.draw.rect(screen, (60, 40, 100), (W // 2 - 300, y - 20, 600, 36))
            pygame.draw.rect(screen, GOLD,           (W // 2 - 300, y - 20, 600, 36), 2)
        screen.blit(font.render(label, True, GOLD if sel else WHITE), (W // 2 - 280, y - 12))
        if i < 3:
            val = SAVE[keys[i]]
            bar = pygame.Rect(W // 2 + 40, y - 8, 220, 16)
            pygame.draw.rect(screen, (40, 30, 60), bar)
            pygame.draw.rect(screen, GOLD, (bar.x, bar.y, int(bar.w * val), bar.h))
            pygame.draw.rect(screen, WHITE, bar, 1)
            screen.blit(small.render(f"{int(val * 100)}%", True, WHITE), (bar.right + 10, y - 10))
        elif i < 5:
            on = SAVE[keys[i]]
            screen.blit(small.render("ON" if on else "OFF", True, GREEN if on else RED),
                        (W // 2 + 100, y - 10))

    sub = small.render("Up/Down select   Left/Right or Enter adjust   Esc back",
                       True, (180, 180, 200))
    screen.blit(sub, sub.get_rect(center=(W // 2, H - 30)))


def draw_controls():
    screen.fill(DARK)
    t = big.render("CONTROLS", True, GOLD)
    screen.blit(t, t.get_rect(center=(W // 2, 60)))

    lines = [
        ("Keyboard",        "Gamepad",        "Action"),
        ("A / Left",        "Stick L / D-L",  "Move left"),
        ("D / Right",       "Stick R / D-R",  "Move right"),
        ("W / Up / Space",  "A / D-Up",       "Jump"),
        ("J",               "B",              "Sword attack (hold = charge)"),
        ("L",               "Y",              "Parry"),
        ("K",               "LB",             "Throw apple"),
        ("I",               "X",              "Dodge roll"),
        ("S",               "RB",             "Stealth"),
        ("ESC",             "Start",          "Pause / back"),
        ("F1",              "",               "Debug overlay"),
    ]
    for i, (k, gp, v) in enumerate(lines):
        y   = 120 + i * 28
        col = GOLD if i == 0 else WHITE
        screen.blit(small.render(k,  True, col), (120, y))
        screen.blit(small.render(gp, True, col), (340, y))
        screen.blit(small.render(v,  True, col), (520, y))

    sub = small.render("Esc to return", True, (200, 200, 200))
    screen.blit(sub, sub.get_rect(center=(W // 2, H - 30)))


def draw_pause(g):
    overlay = pygame.Surface((W, H), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 180))
    screen.blit(overlay, (0, 0))
    t = big.render("PAUSED", True, GOLD)
    screen.blit(t, t.get_rect(center=(W // 2, 120)))

    opts = ["RESUME", "RESTART LEVEL", "SETTINGS", "MAIN MENU"]
    for i, opt in enumerate(opts):
        sel = i == g["pause_idx"]
        col = GOLD if sel else (200, 200, 200)
        y   = 220 + i * 55
        if sel:
            pygame.draw.rect(screen, (60, 40, 100), (W // 2 - 180, y - 22, 360, 40))
            pygame.draw.rect(screen, GOLD,           (W // 2 - 180, y - 22, 360, 40), 2)
        tt = font.render(opt, True, col)
        screen.blit(tt, tt.get_rect(center=(W // 2, y)))


def draw_complete(g):
    win = g["state_name"] == "win"
    if win:
        cx, cy = W // 2, 100
        for i in range(12):
            ang    = i * (math.pi * 2 / 12) + g["victory_t"] * 0.02
            length = 300 + math.sin(g["victory_t"] * 0.1 + i) * 60
            ex     = cx + math.cos(ang) * length
            ey     = cy + math.sin(ang) * length
            pygame.draw.line(screen, (255, 220, 100), (cx, cy), (ex, ey), 2)
        s = pygame.Surface((W, H), pygame.SRCALPHA)
        s.fill((0, 0, 0, 120))
        screen.blit(s, (0, 0))
    else:
        s = pygame.Surface((W, H), pygame.SRCALPHA)
        s.fill((60, 0, 0, min(160, g["defeat_t"] * 3)))
        screen.blit(s, (0, 0))

    last_idx = len(LEVELS) - 1
    endless = bool(g.get("endless_mode"))
    if endless:
        msg = "ENDLESS RUN COMPLETE!" if win else "RUN OVER"
    else:
        msg = ("CAMPAIGN COMPLETE!" if win and g["level"] == last_idx
               else ("LEVEL COMPLETE!" if win else "GAME OVER"))
    col = GOLD if win else (255, 80, 80)
    heading_font = huge
    if heading_font.size(msg)[0] > W - 80:
        heading_font = big
    if heading_font.size(msg)[0] > W - 80:
        heading_font = font
    t = heading_font.render(msg, True, col)
    screen.blit(t, t.get_rect(center=(W // 2, 80)))

    lines = [
        f"Time: {g['elapsed']:.2f}s",
        f"Score: {g['score']}",
        f"Best Combo: x{g['best_combo']}",
        (f"Gems: {g['gems_collected']}" if endless
         else f"Gems: {g['gems_collected']}/{g['gems_total']}"),
        f"Kills: {g['kills']}" + (f"/{ENDLESS_KILL_GOAL}" if endless else ""),
        f"Damage Taken: {g['damage_taken']}",
    ]
    if endless and win:
        lines.append(f"Bosses Defeated: {g.get('endless_bosses', 0)}")
    if win:
        if g.get("stealth_bonus"):
            lines.append("No-Alarm Stealth Bonus: +1000")
        # Remaining-life bonus is already included in g["score"] at level exit.
        lines.append(f"FINAL: {g['score']}")
        if endless:
            lines.append(f"High Score: {g.get('high_score', g['score'])}")
        else:
            grade = ("S" if g["damage_taken"] == 0
                     else ("A" if g["damage_taken"] < 2
                           else ("B" if g["damage_taken"] < 4 else "C")))
            lines.append(f"Grade: {grade}")

    panel_top = 148
    panel_h = len(lines) * 26 + 24
    panel = pygame.Surface((460, panel_h), pygame.SRCALPHA)
    panel.fill((8, 6, 18, 185))
    screen.blit(panel, panel.get_rect(center=(W // 2, panel_top + panel_h // 2)))
    pygame.draw.rect(
        screen, (90, 70, 40),
        (W // 2 - 230, panel_top, 460, panel_h), 1, border_radius=6)

    for i, ln in enumerate(lines):
        tt = small.render(ln, True, WHITE)
        screen.blit(tt, tt.get_rect(center=(W // 2, panel_top + 24 + i * 26)))

    if endless:
        opts = "R / Enter: NEW RUN   Esc: MENU"
    else:
        opts = (("Enter: NEXT  R: REPLAY  Esc: MENU"
                 if g["level"] < last_idx else "Enter: ENDING  R: REPLAY  Esc: MENU") if win
                else "R: RETRY  Esc: MENU")
    tt = small.render(opts, True, (200, 200, 200))
    screen.blit(tt, tt.get_rect(center=(W // 2, H - 60)))
