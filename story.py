"""
story.py — Story intro cards for each level and ending card after level 6.
"""

import pygame

from config import screen, W, H, DARK, GOLD, WHITE, BLUE, font, small, tiny, big
from levels import LEVELS
from themes import THEMES


ENDING_CARD = {
    "title": "DAWN OVER AGRABAH",
    "lines": [
        "The Grand Vizier falls before the Sultan's throne.",
        "Aladdin draws the stolen Sultan's Seal from the Vizier's robes,",
        "exposing the plot to drain the city's lamp-oil and fire-spirit.",
        "As dawn breaks, the decree is torn in two and peace returns.",
    ],
    "footer": "Thank you for playing Desert Rogue: Endless Sands!",
}


def get_story_card(level_idx):
    """Return structured story card metadata for the given level index."""
    lv = LEVELS[level_idx]
    return {
        "level_num": level_idx + 1,
        "name": lv["name"],
        "theme": lv["theme"],
        "story": lv.get("story", ""),
        "teach": lv.get("teach", ""),
    }


def get_ending_card():
    """Return structured ending story card metadata after level 6."""
    return dict(ENDING_CARD)


def _wrap_text(text, fnt, max_w):
    """Wrap text into lines that fit within max_w pixels."""
    words = text.split()
    lines, cur = [], ""
    for word in words:
        trial = f"{cur} {word}".strip()
        if fnt.size(trial)[0] <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_story_card(g):
    """Draw the pre-level story text card."""
    card = get_story_card(g["level"])
    th = THEMES[card["theme"]]
    screen.fill(DARK)

    # Subtle themed banner strip
    pygame.draw.rect(screen, th["brick_dark"], (0, 0, W, 140))
    pygame.draw.line(screen, GOLD, (0, 140), (W, 140), 2)

    chapter = small.render(f"CHAPTER {card['level_num']} OF {len(LEVELS)}", True, th["accent"])
    screen.blit(chapter, chapter.get_rect(center=(W // 2, 48)))

    title = big.render(card["name"].upper(), True, GOLD)
    screen.blit(title, title.get_rect(center=(W // 2, 95)))

    panel = pygame.Rect(110, 180, W - 220, 230)
    pygame.draw.rect(screen, (20, 16, 44), panel, border_radius=12)
    pygame.draw.rect(screen, GOLD, panel, 2, border_radius=12)

    lines = _wrap_text(card["story"], font, panel.w - 70)
    y0 = panel.y + 48
    for i, ln in enumerate(lines):
        surf = font.render(ln, True, WHITE)
        screen.blit(surf, surf.get_rect(center=(W // 2, y0 + i * 36)))

    if card["teach"]:
        cue_box = pygame.Rect(panel.x + 40, panel.bottom - 58, panel.w - 80, 38)
        pygame.draw.rect(screen, (32, 28, 66), cue_box, border_radius=6)
        pygame.draw.rect(screen, BLUE, cue_box, 1, border_radius=6)
        cue = small.render(f"TIP: {card['teach']}", True, (180, 225, 255))
        screen.blit(cue, cue.get_rect(center=cue_box.center))

    prompt = small.render("Press Enter or Space to begin   (Esc: Menu)", True, (200, 200, 220))
    screen.blit(prompt, prompt.get_rect(center=(W // 2, H - 45)))


def draw_ending_card(g):
    """Draw the final epilogue story card after completing Level 6."""
    card = get_ending_card()
    screen.fill((16, 10, 28))

    pygame.draw.rect(screen, (48, 18, 36), (0, 0, W, 130))
    pygame.draw.line(screen, GOLD, (0, 130), (W, 130), 2)

    title = big.render(card["title"], True, GOLD)
    screen.blit(title, title.get_rect(center=(W // 2, 72)))

    panel = pygame.Rect(90, 165, W - 180, 250)
    pygame.draw.rect(screen, (24, 16, 42), panel, border_radius=12)
    pygame.draw.rect(screen, GOLD, panel, 2, border_radius=12)

    for i, ln in enumerate(card["lines"]):
        surf = small.render(ln, True, WHITE)
        screen.blit(surf, surf.get_rect(center=(W // 2, panel.y + 48 + i * 36)))

    foot = font.render(card["footer"], True, GOLD)
    screen.blit(foot, foot.get_rect(center=(W // 2, panel.bottom - 38)))

    prompt = small.render("Press Enter or Space to return to Title", True, (200, 200, 220))
    screen.blit(prompt, prompt.get_rect(center=(W // 2, H - 45)))
