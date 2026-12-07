"""
audio.py — Sound effects, music generation and playback.
"""

import math
import struct
import array
import pygame

from save import SAVE

AUDIO_RATE = 22050

CURRENT_MUSIC = None
MUSIC_CHANNEL = None


def sfx_volume():
    return SAVE["volume_master"] * SAVE["volume_sfx"]


def music_volume():
    return SAVE["volume_master"] * SAVE["volume_music"]


def apply_volumes():
    global MUSIC_CHANNEL
    if MUSIC_CHANNEL:
        try:
            MUSIC_CHANNEL.set_volume(music_volume())
        except Exception:
            pass


def make_sound(f0, f1, ms, vol=0.3, wave="sine"):
    rate = AUDIO_RATE
    n = max(1, int(rate * ms / 1000))
    data, phase = [], 0.0
    for i in range(n):
        f = f0 + (f1 - f0) * i / n
        phase += 2 * math.pi * f / rate
        s = math.sin(phase)
        if wave == "square":
            s = 1.0 if s > 0 else -1.0
        elif wave == "saw":
            s = 2.0 * (phase / (2 * math.pi) % 1.0) - 1.0
        env = 1 - i / n
        data.append(int(32767 * vol * env * s))
    return pygame.mixer.Sound(buffer=struct.pack("<%dh" % n, *data))


SOUNDS = {}
try:
    SOUNDS = {
        "jump":           make_sound(300, 600, 120),
        "land":           make_sound(200, 100, 60, 0.2),
        "sword":          make_sound(900, 300, 100, wave="saw"),
        "charge":         make_sound(260, 720, 240, 0.22),
        "sword_heavy":    make_sound(600, 200, 180, 0.4, wave="saw"),
        "hit":            make_sound(200, 100, 120, 0.4),
        "throw":          make_sound(500, 700, 80),
        "parry":          make_sound(1200, 600, 80),
        "perfect":        make_sound(1500, 2000, 150),
        "gem":            make_sound(900, 1400, 120),
        "apple":          make_sound(700, 900, 80),
        "hurt":           make_sound(300, 80, 300, 0.4),
        "roll":           make_sound(150, 400, 80),
        "stealth":        make_sound(600, 200, 200),
        "fire":           make_sound(400, 200, 150, wave="saw"),
        "fireball":       make_sound(520, 180, 130, 0.3, wave="saw"),
        "win":            make_sound(500, 1200, 600),
        "boss":           make_sound(150, 80, 400, 0.5, wave="saw"),
        "select":         make_sound(600, 900, 60),
        "combo":          make_sound(800, 1200, 100),
        "victory_jingle": make_sound(500, 1500, 800, 0.5),
        "defeat_sting":   make_sound(400, 80, 900, 0.5, wave="saw"),
        "achievement":    make_sound(1000, 1800, 300, 0.4),
        "arrow":          make_sound(950, 420, 90, 0.25, wave="triangle"),
        "alarm":          make_sound(880, 620, 260, 0.35, wave="square"),
        "crumble":        make_sound(180, 70, 180, 0.3, wave="saw"),
        "reflect":        make_sound(1100, 1750, 140, 0.35),
        "spike":          make_sound(280, 110, 140, 0.35, wave="saw"),
        "block":          make_sound(740, 520, 90, 0.3, wave="square"),
    }
except Exception:
    SOUNDS = {}


def play(name):
    if name in SOUNDS:
        try:
            snd = SOUNDS[name]
            snd.set_volume(sfx_volume())
            snd.play()
        except Exception:
            pass


def note_freq(semi):
    return 440.0 * (2 ** (semi / 12.0))


def build_track(notes, bpm, wave="sine", bass_notes=None, vol=0.35):
    beat_s = 60.0 / bpm
    rate = AUDIO_RATE
    samples = array.array("h")
    total_beats = sum(d for _, d in notes)
    total_samples = max(1, int(total_beats * beat_s * rate))
    mel_buf = [0.0] * total_samples
    idx = 0
    for semi, dur_beats in notes:
        dur_samples = int(dur_beats * beat_s * rate)
        if semi is None:
            idx += dur_samples
            continue
        f = note_freq(semi)
        for i in range(dur_samples):
            if idx + i >= total_samples:
                break
            t = i / rate
            env = min(1.0, i / (rate * 0.02)) * min(1.0, (dur_samples - i) / (rate * 0.05))
            s = math.sin(2 * math.pi * f * t)
            if wave == "square":
                s = 1.0 if s > 0 else -1.0
            elif wave == "triangle":
                s = 2 * abs(2 * (f * t % 1) - 1) - 1
            mel_buf[idx + i] += s * env * 0.6
        idx += dur_samples
    if bass_notes:
        idx = 0
        for semi, dur_beats in bass_notes:
            dur_samples = int(dur_beats * beat_s * rate)
            if semi is None:
                idx += dur_samples
                continue
            f = note_freq(semi)
            for i in range(dur_samples):
                if idx + i >= total_samples:
                    break
                env = min(1.0, i / (rate * 0.02)) * min(1.0, (dur_samples - i) / (rate * 0.05))
                mel_buf[idx + i] += math.sin(2 * math.pi * f * (i / rate)) * env * 0.4
            idx += dur_samples
    peak = max(1.0, max(abs(x) for x in mel_buf))
    for x in mel_buf:
        samples.append(int(32767 * vol * (x / peak)))
    return pygame.mixer.Sound(buffer=samples.tobytes())


MUSIC = {}
try:
    menu_melody = [(3, 0.5), (7, 0.5), (10, 1.0), (7, 0.5), (3, 0.5), (0, 1.0),
                   (-2, 0.5), (0, 0.5), (3, 1.0), (0, 0.5), (-2, 0.5), (-5, 1.0)]
    MUSIC["menu"] = build_track(menu_melody, 84,
                                bass_notes=[(-9, 1.0)] * 8, vol=0.25)

    dung_melody = [(-3, 1.0), (0, 1.0), (-1, 0.5), (-3, 0.5), (-5, 2.0),
                   (-3, 1.0), (0, 1.0), (2, 1.0), (0, 1.0)]
    MUSIC["dungeon"] = build_track(dung_melody, 72, wave="triangle",
                                   bass_notes=[(-12, 2.0), (-12, 2.0),
                                               (-10, 2.0), (-10, 2.0)], vol=0.22)

    lava_melody = [(3, 0.25), (3, 0.25), (7, 0.25), (3, 0.25), (5, 0.5), (3, 0.5),
                   (3, 0.25), (3, 0.25), (8, 0.25), (7, 0.25), (5, 0.5), (3, 0.5),
                   (0, 0.25), (0, 0.25), (3, 0.25), (0, 0.25), (2, 0.5), (0, 0.5)]
    MUSIC["lava"] = build_track(lava_melody, 132, wave="square",
                                bass_notes=[(-9, 0.5)] * 20, vol=0.18)

    pal_melody = [(7, 0.5), (10, 0.5), (12, 1.0), (10, 0.5), (7, 0.5), (5, 1.0),
                  (3, 0.5), (5, 0.5), (7, 1.0), (5, 0.5), (3, 0.5), (0, 1.0),
                  (-2, 0.5), (0, 0.5), (3, 0.5), (5, 0.5), (7, 2.0)]
    MUSIC["palace"] = build_track(pal_melody, 90,
                                  bass_notes=[(-5, 1.0), (-5, 1.0), (-7, 1.0), (-7, 1.0),
                                              (-9, 1.0), (-9, 1.0), (-12, 1.0), (-12, 1.0)],
                                  vol=0.22)

    boss_melody = [(-3, 0.25), (-3, 0.25), (0, 0.25), (-3, 0.25), (-1, 0.5),
                   (-3, 0.25), (-3, 0.25),
                   (-5, 0.25), (-5, 0.25), (-3, 0.25), (-5, 0.25), (-7, 0.5), (-5, 0.5)]
    MUSIC["boss"] = build_track(boss_melody, 144, wave="square",
                                bass_notes=[(-15, 0.5), (-15, 0.5), (-13, 0.5), (-13, 0.5),
                                            (-12, 0.5), (-12, 0.5), (-10, 0.5), (-10, 0.5)],
                                vol=0.20)

    market_melody = [(0, 0.5), (3, 0.5), (4, 0.5), (7, 0.5), (4, 0.5), (3, 0.5), (0, 1.0),
                     (-1, 0.5), (0, 0.5), (3, 0.5), (4, 0.5), (3, 1.0), (0, 1.0)]
    MUSIC["market"] = build_track(market_melody, 96, wave="triangle",
                                  bass_notes=[(-12, 1.0), (-9, 1.0), (-12, 1.0), (-8, 1.0)] * 2,
                                  vol=0.22)

    desert_melody = [(2, 0.5), (5, 0.5), (7, 1.0), (8, 0.5), (7, 0.5), (5, 1.0),
                     (2, 0.5), (4, 0.5), (5, 1.0), (4, 0.5), (2, 0.5), (0, 1.0)]
    MUSIC["desert"] = build_track(desert_melody, 112,
                                  bass_notes=[(-10, 1.0), (-10, 1.0), (-7, 1.0), (-9, 1.0)] * 2,
                                  vol=0.22)

    throne_melody = [(0, 0.5), (0, 0.5), (7, 1.0), (6, 0.5), (5, 0.5), (3, 1.0),
                     (0, 0.5), (3, 0.5), (6, 1.0), (5, 0.5), (3, 0.5), (0, 1.0)]
    MUSIC["throne"] = build_track(throne_melody, 108, wave="saw",
                                  bass_notes=[(-12, 1.0), (-12, 1.0), (-10, 1.0), (-9, 1.0)] * 2,
                                  vol=0.18)

    # Shadow Realm - haunting, gothic cathedral atmosphere
    shadow_melody = [(0, 1.0), (-5, 0.5), (0, 0.5), (3, 1.0), (7, 0.5), (5, 0.5), (3, 1.0),
                     (-2, 1.0), (0, 0.5), (3, 0.5), (7, 1.0), (5, 0.5), (3, 0.5), (0, 2.0),
                     (-5, 1.0), (0, 1.0), (3, 0.5), (7, 0.5), (10, 1.0), (7, 0.5), (3, 1.5)]
    MUSIC["shadow"] = build_track(shadow_melody, 78, wave="triangle",
                                  bass_notes=[(-15, 2.0), (-15, 2.0), (-12, 2.0), (-12, 2.0),
                                              (-17, 2.0), (-17, 2.0), (-12, 2.0), (-12, 2.0)],
                                  vol=0.20)

    # Bone Wastes - dry, skeletal, ancient
    bone_melody = [(-2, 0.5), (0, 0.5), (3, 1.0), (0, 0.5), (-2, 0.5), (-5, 1.0),
                   (0, 0.5), (3, 0.5), (5, 1.0), (3, 0.5), (0, 0.5), (-2, 1.0),
                   (-5, 0.5), (-2, 0.5), (0, 1.0), (3, 0.5), (5, 0.5), (7, 1.0)]
    MUSIC["bone"] = build_track(bone_melody, 96, wave="square",
                                bass_notes=[(-14, 1.0), (-14, 1.0), (-11, 1.0), (-11, 1.0),
                                            (-9, 1.0), (-9, 1.0), (-12, 1.0), (-12, 1.0)] * 2,
                                vol=0.18)

    # Void Between - cosmic, unsettling, reality-bending
    void_melody = [(0, 0.5), (3, 0.5), (7, 0.5), (10, 0.5), (7, 0.5), (3, 0.5), (0, 1.0),
                   (-5, 0.5), (0, 0.5), (3, 0.5), (7, 1.0), (10, 0.5), (7, 0.5), (3, 1.0),
                   (0, 0.5), (-2, 0.5), (0, 0.5), (3, 1.0), (7, 0.5), (10, 1.0), (7, 2.0)]
    MUSIC["void"] = build_track(void_melody, 84, wave="saw",
                                bass_notes=[(-18, 2.0), (-18, 2.0), (-15, 2.0), (-15, 2.0),
                                            (-12, 2.0), (-12, 2.0), (-15, 2.0), (-15, 2.0)],
                                vol=0.16)
except Exception:
    MUSIC = {}


def play_music(name, force=False):
    global CURRENT_MUSIC, MUSIC_CHANNEL
    if name == CURRENT_MUSIC and not force:
        apply_volumes()
        return
    CURRENT_MUSIC = name
    if MUSIC_CHANNEL:
        try:
            MUSIC_CHANNEL.stop()
        except Exception:
            pass
        MUSIC_CHANNEL = None
    if name in MUSIC:
        try:
            MUSIC_CHANNEL = MUSIC[name].play(loops=-1)
            apply_volumes()
        except Exception:
            pass
