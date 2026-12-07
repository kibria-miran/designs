"""
level_gen.py — Randomized procedural chunk generator for Endless Mode.
"""

import random
import time
import pygame
from config import GROUND, W


def _get_make_enemy():
    from entities import make_enemy
    return make_enemy


def generate_run_seed(seed=None):
    if seed is not None and seed != 0:
        return int(seed)
    return (random.SystemRandom().randint(100_000, 999_999_999) ^ (time.time_ns() & 0xFFFFFFFF)) or 424242


RUN_THEMES = [
    {"name": "Golden Mirage", "sky_top": (28, 18, 52), "sky_bot": (214, 118, 54), "sand": (218, 166, 86), "gem_tint": (64, 230, 210)},
    {"name": "Crimson Dusk", "sky_top": (38, 12, 28), "sky_bot": (196, 62, 68), "sand": (188, 112, 74), "gem_tint": (255, 210, 80)},
    {"name": "Midnight Oasis", "sky_top": (10, 20, 44), "sky_bot": (34, 96, 128), "sand": (146, 154, 118), "gem_tint": (120, 255, 160)},
    {"name": "Amethyst Storm", "sky_top": (24, 14, 48), "sky_bot": (118, 66, 168), "sand": (176, 142, 168), "gem_tint": (90, 210, 255)},
    {"name": "Sunbleached Dunes", "sky_top": (64, 118, 168), "sky_bot": (242, 198, 122), "sand": (232, 192, 118), "gem_tint": (255, 95, 145)},
]

# Endless mode rotates through the full campaign palettes so a long run keeps
# changing scenery instead of repeating one theme forever.  The cycle order
# follows the campaign's progression (dungeon -> void) and then loops.
ENDLESS_THEME_ORDER = [
    "dungeon", "lava", "market", "desert", "palace",
    "throne", "shadow", "bone", "void",
]

# A biome lasts this many generated chunks before the palette advances.
CHUNKS_PER_BIOME = 4


def theme_label(theme_name):
    """Human-readable label for a palette key (used by HUD / toasts)."""
    return {
        "dungeon": "Dungeon Depths",
        "lava": "Lava Escape",
        "market": "Bazaar by Night",
        "desert": "Desert Caravan",
        "palace": "Palace Gardens",
        "throne": "Throne Room",
        "shadow": "Shadow Realm",
        "bone": "Bone Wastes",
        "void": "Void Between",
    }.get(theme_name, str(theme_name).replace("_", " ").title())



CHUNK_POOL = [
    {
        "name": "flat",
        "width": 600,
        "platforms": [],
        "gaps": [],
        "stairs": [],
        "enemy_zone": {"guards": 1, "bats": 0, "archers": 0, "mages": 0},
        "pickups": [("gem", 150, -70), ("gem", 300, -70), ("apple", 450, -28)],
    },
    {
        "name": "small_gap",
        "width": 800,
        "platforms": [],
        "gaps": [(320, 105)],
        "stairs": [],
        "enemy_zone": {"guards": 1, "bats": 1, "archers": 0, "mages": 0},
        "pickups": [("gem", 120, -70), ("gem", 520, -70), ("apple", 660, -28)],
    },
    {
        "name": "gap_platform",
        "width": 900,
        "platforms": [(330, -80, 165, 16)],
        "gaps": [(300, 160)],
        "stairs": [],
        "enemy_zone": {"guards": 2, "bats": 0, "archers": 1, "mages": 0},
        "pickups": [("gem", 150, -70), ("gem", 412, -108), ("gem", 710, -70)],
    },
    {
        "name": "stairs_up",
        "width": 820,
        "platforms": [],
        "gaps": [],
        "stairs": [(190, -50, 65, 32, 3)],
        "enemy_zone": {"guards": 2, "bats": 1, "archers": 0, "mages": 0},
        "pickups": [("gem", 110, -70), ("gem", 320, -135), ("gem", 540, -70), ("heart", 680, -28)],
    },
    {
        "name": "stairs_down",
        "width": 820,
        "platforms": [],
        "gaps": [],
        "stairs": [(500, -105, 65, 32, 3)],
        "enemy_zone": {"guards": 1, "bats": 1, "archers": 1, "mages": 0},
        "pickups": [("gem", 150, -70), ("gem", 410, -70), ("apple", 650, -28)],
    },
    {
        "name": "double_gap",
        "width": 1020,
        "platforms": [(265, -80, 155, 16), (575, -80, 155, 16)],
        "gaps": [(240, 105), (550, 105)],
        "stairs": [],
        "enemy_zone": {"guards": 2, "bats": 1, "archers": 1, "mages": 0},
        "pickups": [("gem", 110, -70), ("gem", 342, -108), ("gem", 820, -70)],
    },
    {
        "name": "gauntlet",
        "width": 940,
        "platforms": [(190, -80, 165, 16), (470, -80, 165, 16), (690, -125, 165, 16)],
        "gaps": [],
        "stairs": [],
        "enemy_zone": {"guards": 2, "bats": 2, "archers": 1, "mages": 1},
        "pickups": [("gem", 100, -105), ("gem", 272, -108), ("gem", 772, -152), ("apple", 880, -28)],
    },
    {
        "name": "high_platforms",
        "width": 920,
        "platforms": [
            (150, -80, 165, 16),
            (350, -120, 165, 16),
            (555, -85, 165, 16),
            (745, -120, 155, 16),
        ],
        "gaps": [],
        "stairs": [],
        "enemy_zone": {"guards": 1, "bats": 2, "archers": 1, "mages": 0},
        "pickups": [("gem", 232, -108), ("gem", 432, -148), ("gem", 637, -112), ("gem", 822, -148)],
    },
    {
        "name": "mixed",
        "width": 1020,
        "platforms": [(385, -85, 165, 16), (695, -85, 165, 16)],
        "gaps": [(225, 105), (595, 95)],
        "stairs": [(75, -50, 55, 24, 2)],
        "enemy_zone": {"guards": 2, "bats": 1, "archers": 1, "mages": 1},
        "pickups": [("gem", 100, -70), ("gem", 467, -112), ("gem", 777, -112), ("heart", 940, -28)],
    },
    {
        "name": "long_flat",
        "width": 1200,
        "platforms": [],
        "gaps": [],
        "stairs": [],
        "enemy_zone": {"guards": 2, "bats": 1, "archers": 0, "mages": 0},
        "pickups": [
            ("gem", 150, -70), ("gem", 350, -70), ("gem", 550, -70),
            ("gem", 750, -70), ("gem", 950, -70),
            ("apple", 300, -28), ("apple", 700, -28), ("apple", 1100, -28),
            ("heart", 1000, -28),
        ],
    },
    {
        "name": "spike_pit",
        "width": 900,
        "platforms": [(200, -100, 140, 16), (560, -100, 140, 16)],
        "gaps": [],
        "stairs": [],
        "enemy_zone": {"guards": 1, "bats": 0, "archers": 1, "mages": 0},
        "pickups": [("gem", 270, -128), ("gem", 630, -128), ("apple", 780, -28)],
        "spikes_override": [(320, GROUND - 18, 220, 18), (500, GROUND - 18, 120, 18)],
    },
    {
        "name": "twin_towers",
        "width": 1000,
        "platforms": [
            (120, -70, 110, 16), (250, -140, 110, 16), (380, -210, 110, 16),
            (520, -210, 110, 16), (650, -140, 110, 16), (780, -70, 110, 16),
        ],
        "gaps": [],
        "stairs": [],
        "enemy_zone": {"guards": 0, "bats": 2, "archers": 2, "mages": 0},
        "pickups": [("gem", 175, -98), ("gem", 305, -168), ("gem", 435, -238),
                    ("gem", 575, -238), ("gem", 705, -168), ("heart", 835, -98)],
    },
    {
        "name": "chasm_leap",
        "width": 1100,
        "platforms": [],
        "gaps": [(380, 180), (700, 160)],
        "stairs": [],
        "enemy_zone": {"guards": 2, "bats": 1, "archers": 0, "mages": 1},
        "pickups": [("gem", 150, -70), ("gem", 550, -70), ("gem", 900, -70),
                    ("apple", 250, -28), ("apple", 820, -28)],
    },
    {
        "name": "rising_hurdles",
        "width": 980,
        "platforms": [],
        "gaps": [],
        "stairs": [(120, -40, 55, 24, 2), (380, -70, 55, 24, 3),
                   (640, -100, 55, 24, 4)],
        "enemy_zone": {"guards": 1, "bats": 1, "archers": 1, "mages": 1},
        "pickups": [("gem", 200, -90), ("gem", 470, -150), ("gem", 730, -210),
                    ("heart", 900, -28)],
    },
    {
        "name": "bridge_run",
        "width": 1150,
        "platforms": [(180, -60, 90, 16), (330, -60, 90, 16),
                      (480, -60, 90, 16), (630, -60, 90, 16),
                      (780, -60, 90, 16), (930, -60, 90, 16)],
        "gaps": [],
        "stairs": [],
        "enemy_zone": {"guards": 1, "bats": 2, "archers": 2, "mages": 0},
        "pickups": [("gem", 225, -88), ("gem", 375, -88), ("gem", 525, -88),
                    ("gem", 675, -88), ("gem", 825, -88), ("gem", 975, -88)],
    },
]

DIFFICULTY_TIERS = [
    (0, ["flat", "long_flat", "small_gap", "stairs_up", "stairs_down", "high_platforms"]),
    (600, ["flat", "long_flat", "small_gap", "gap_platform", "stairs_up", "stairs_down",
           "high_platforms", "mixed", "rising_hurdles", "twin_towers"]),
    (1800, ["small_gap", "gap_platform", "stairs_up", "stairs_down", "high_platforms",
            "mixed", "double_gap", "rising_hurdles", "bridge_run", "spike_pit"]),
    (3500, ["gap_platform", "double_gap", "high_platforms", "mixed", "gauntlet",
            "bridge_run", "chasm_leap", "spike_pit", "twin_towers"]),
    (6000, ["double_gap", "mixed", "gauntlet", "high_platforms", "chasm_leap",
            "spike_pit", "twin_towers", "bridge_run"]),
]

MAX_GAP_WIDTH = 135
MAX_PLATFORM_HEIGHT = 130
CHUNK_AHEAD = 3
CHUNK_BEHIND = 1


def get_available_chunks(distance):
    for threshold, chunks in reversed(DIFFICULTY_TIERS):
        if distance >= threshold:
            return chunks
    return DIFFICULTY_TIERS[0][1]


def get_chunk_by_name(name):
    for chunk in CHUNK_POOL:
        if chunk["name"] == name:
            return chunk
    return CHUNK_POOL[0]


def calculate_difficulty(distance):
    capped = min(max(0.0, distance), 15000.0)
    return capped / 15000.0


def get_enemy_spawn_count(base_count, difficulty):
    if base_count <= 0:
        return 0
    scaled = base_count + int(round(difficulty * 2.0))
    return min(scaled, base_count + 2)


def get_pickup_spawn_chance(base_chance, difficulty):
    reduced = base_chance * (1.0 - difficulty * 0.35)
    return max(reduced, base_chance * 0.45)


class LevelGenerator:
    def __init__(self, seed=None):
        self.seed = generate_run_seed(seed)
        self.rng = random.Random(self.seed)
        self.theme = ENDLESS_THEME_ORDER[0]
        self._recent_chunks = []
        self.chunks = []
        self._chunk_serial = 0
        self.total_width = 0
        self.last_safe_x = 120
        self.last_safe_y = GROUND
        self.distance_traveled = 0
        self.gems_collected = 0
        self.kills = 0
        self._generate_initial_chunks()

    def reset(self, seed=None):
        self.seed = generate_run_seed(seed)
        self.rng = random.Random(self.seed)
        self.theme = ENDLESS_THEME_ORDER[0]
        self._recent_chunks = []
        self.chunks = []
        self._chunk_serial = 0
        self.total_width = 0
        self.last_safe_x = 120
        self.last_safe_y = GROUND
        self.distance_traveled = 0
        self.gems_collected = 0
        self.kills = 0
        self._generate_initial_chunks()

    def _pick_varied_chunk(self, candidates):
        pool = [c for c in candidates if c not in self._recent_chunks[-2:]] or candidates
        if len(pool) > 1 and self._recent_chunks and self._recent_chunks[-1] in pool:
            pool = [c for c in pool if c != self._recent_chunks[-1]] or pool
        choice = self.rng.choice(pool)
        self._recent_chunks.append(choice)
        if len(self._recent_chunks) > 5:
            self._recent_chunks.pop(0)
        return choice

    def _generate_initial_chunks(self):
        self._biome_cycle = list(ENDLESS_THEME_ORDER)
        self.rng.shuffle(self._biome_cycle)
        all_names = [c["name"] for c in CHUNK_POOL]
        for _ in range(5):
            self._append_chunk(self._pick_varied_chunk(all_names))

    def _append_chunk(self, name):
        template = get_chunk_by_name(name)
        start_x = self.total_width
        chunk_data = {
            "template": template,
            "start_x": start_x,
            "spawned": False,
            # Every chunk remembers its biome, so walking back and forth never
            # changes the scenery of an area you have already visited.
            "theme": (getattr(self, "_biome_cycle", None) or ENDLESS_THEME_ORDER)[
                (self._chunk_serial // CHUNKS_PER_BIOME) % len(ENDLESS_THEME_ORDER)
            ],
            "platforms": [],
            "ground_segments": [],
            "enemies": [],
            "gems": [],
            "apples": [],
            "hearts": [],
            "spikes": [],
        }
        self._build_chunk(chunk_data)
        self.chunks.append(chunk_data)
        self._chunk_serial += 1
        self.total_width += template["width"]

    def _append_random_chunk(self):
        all_names = [c["name"] for c in CHUNK_POOL]
        name = self._pick_varied_chunk(all_names)
        self._append_chunk(name)

    def _build_chunk(self, chunk_data):
        tpl = chunk_data["template"]
        sx = chunk_data["start_x"]
        difficulty = calculate_difficulty(sx)

        # Pitfalls removed: continuous solid ground across each chunk
        ground_segments = [(sx, sx + tpl["width"])]
        chunk_data["ground_segments"] = ground_segments

        for px, py, pw, ph in tpl.get("platforms", []):
            x_shift = self.rng.randint(-45, 45)
            y_shift = self.rng.randint(-25, 20)
            w_shift = self.rng.randint(-20, 30)
            clamped_y = max(-MAX_PLATFORM_HEIGHT, min(-45, py + y_shift))
            rand_px = max(40, min(tpl["width"] - 120, px + x_shift))
            chunk_data["platforms"].append(pygame.Rect(sx + rand_px, GROUND + clamped_y, max(90, pw + w_shift), ph))

        for stair_x, stair_y, stair_w, stair_h, count in tpl.get("stairs", []):
            for i in range(count):
                step_x = sx + stair_x + i * stair_w
                step_y = GROUND + max(-MAX_PLATFORM_HEIGHT, stair_y - i * stair_h)
                chunk_data["platforms"].append(pygame.Rect(step_x, step_y, stair_w, stair_h))

        zone = dict(tpl.get("enemy_zone", {}))
        if sx > 1200 and self.rng.random() < 0.35:
            extra_type = self.rng.choice(["bats", "archers", "mages"])
            zone[extra_type] = zone.get(extra_type, 0) + 1

        self._spawn_enemies(chunk_data, zone, difficulty)
        self._spawn_pickups(chunk_data, tpl.get("pickups", []), difficulty)

        if sx > 900 and difficulty > 0.15:
            for seg_start, seg_end in ground_segments:
                if seg_end - seg_start > 420 and self.rng.random() < 0.14 * difficulty:
                    spike_x = self.rng.randint(seg_start + 90, seg_end - 140)
                    chunk_data["spikes"].append(pygame.Rect(spike_x, GROUND - 18, 56, 18))

        # Explicit spike pits defined by the chunk template
        for sp_x, sp_y, sp_w, sp_h in tpl.get("spikes_override", []):
            chunk_data["spikes"].append(pygame.Rect(sx + sp_x, sp_y, sp_w, sp_h))

    def _spawn_enemies(self, chunk_data, zone, difficulty):
        tpl = chunk_data["template"]
        sx = chunk_data["start_x"]
        make_enemy = _get_make_enemy()

        for _ in range(get_enemy_spawn_count(zone.get("guards", 0), difficulty)):
            x = sx + self.rng.randint(120, max(140, tpl["width"] - 120))
            patrol_lo = max(sx + 30, x - 140)
            patrol_hi = min(sx + tpl["width"] - 30, x + 140)
            chunk_data["enemies"].append(make_enemy({
                "type": "guard",
                "x": x,
                "y": GROUND - 48,
                "lo": patrol_lo,
                "hi": max(patrol_lo + 40, patrol_hi),
            }))

        for _ in range(get_enemy_spawn_count(zone.get("bats", 0), difficulty)):
            x = sx + self.rng.randint(120, max(140, tpl["width"] - 120))
            y = GROUND - self.rng.randint(135, 190)
            patrol_lo = max(sx + 30, x - 170)
            patrol_hi = min(sx + tpl["width"] - 30, x + 170)
            chunk_data["enemies"].append(make_enemy({
                "type": "bat",
                "x": x,
                "y": y,
                "lo": patrol_lo,
                "hi": max(patrol_lo + 40, patrol_hi),
            }))

        for _ in range(get_enemy_spawn_count(zone.get("archers", 0), difficulty)):
            x = sx + self.rng.randint(150, max(170, tpl["width"] - 150))
            y = GROUND - 48
            for pl in chunk_data["platforms"]:
                if pl.left <= x <= pl.right:
                    y = pl.top - 48
                    break
            patrol_lo = max(sx + 30, x - 100)
            patrol_hi = min(sx + tpl["width"] - 30, x + 100)
            chunk_data["enemies"].append(make_enemy({
                "type": "archer",
                "x": x,
                "y": y,
                "lo": patrol_lo,
                "hi": max(patrol_lo + 40, patrol_hi),
            }))

        for _ in range(get_enemy_spawn_count(zone.get("mages", 0), difficulty)):
            x = sx + self.rng.randint(150, max(170, tpl["width"] - 150))
            y = GROUND - 48
            for pl in chunk_data["platforms"]:
                if pl.left <= x <= pl.right:
                    y = pl.top - 48
                    break
            patrol_lo = max(sx + 30, x - 90)
            patrol_hi = min(sx + tpl["width"] - 30, x + 100)
            chunk_data["enemies"].append(make_enemy({
                "type": "mage",
                "x": x,
                "y": y,
                "lo": patrol_lo,
                "hi": max(patrol_lo + 40, patrol_hi),
            }))

    def _spawn_pickups(self, chunk_data, pickups, difficulty):
        sx = chunk_data["start_x"]
        gem_chance = get_pickup_spawn_chance(1.0, difficulty)
        # Endless runs always keep apples flowing: they are the ammo supply.
        apple_chance = 1.0
        heart_chance = get_pickup_spawn_chance(0.4, difficulty)

        for ptype, px, py in pickups:
            roll = self.rng.random()
            if ptype == "gem" and roll > gem_chance:
                continue
            if ptype == "apple" and roll > apple_chance:
                continue
            if ptype == "heart" and roll > heart_chance:
                continue

            x = sx + px + (self.rng.randint(-18, 18) if ptype == "gem" else 0)
            y = GROUND + max(-MAX_PLATFORM_HEIGHT - 20, py)
            for pl in chunk_data["platforms"]:
                if pl.left <= x <= pl.right:
                    y = pl.top + max(-75, py)
                    break

            rect = pygame.Rect(x - 10, y - 10, 20, 20)
            if ptype == "gem":
                chunk_data["gems"].append(rect)
            elif ptype == "apple":
                chunk_data["apples"].append(rect)
            elif ptype == "heart":
                chunk_data["hearts"].append(rect)

    def record_safe_position(self, x, ground_segments, spikes, floor_y=GROUND):
        for left, right in ground_segments:
            if left + 24 <= x <= right - 52:
                test_rect = pygame.Rect(int(x) - 10, floor_y - 20, 48, 22)
                if not any(test_rect.colliderect(sp) for sp in spikes):
                    self.last_safe_x = int(x)
                    self.last_safe_y = int(floor_y)
                    return

    def find_nearest_safe_spot(self, ground_segments, platforms, spikes, min_x=0):
        # Prefer the recorded safe spot if it is still ahead of the one-way wall
        if self.last_safe_x >= min_x:
            for left, right in ground_segments:
                if left + 24 <= self.last_safe_x <= right - 52:
                    spot = pygame.Rect(self.last_safe_x - 10, GROUND - 56, 48, 56)
                    if not any(spot.colliderect(sp) for sp in spikes):
                        return self.last_safe_x, GROUND

        # Otherwise scan ahead for the first clean landing
        for left, right in sorted(ground_segments, key=lambda seg: seg[0]):
            if right - left >= 80 and right >= min_x + 48:
                sx = max(int(left + 32), int(min_x))
                spot = pygame.Rect(sx - 10, GROUND - 56, 48, 56)
                if not any(spot.colliderect(sp) for sp in spikes):
                    self.last_safe_x = sx
                    self.last_safe_y = GROUND
                    return sx, GROUND

        # Fallback to a platform ahead of the wall, else the first platform
        ahead = [pl for pl in platforms if pl.right >= min_x]
        if ahead:
            pl = ahead[0]
            sx = int(pl.centerx)
            self.last_safe_x = sx
            self.last_safe_y = pl.top
            return sx, pl.top
        if platforms:
            pl = platforms[0]
            sx = int(pl.centerx)
            self.last_safe_x = sx
            self.last_safe_y = pl.top
            return sx, pl.top

        return max(120, min_x), GROUND

    def get_theme_at(self, x):
        """Return the biome palette key for a world-x position.

        Chunks are kept for the whole run (endless mode allows backtracking),
        so this is always stable for a given area.
        """
        if not self.chunks:
            return self.theme
        for chunk in self.chunks:
            start = chunk["start_x"]
            if start <= x < start + chunk["template"]["width"]:
                return chunk.get("theme", self.theme)
        if x < self.chunks[0]["start_x"]:
            return self.chunks[0].get("theme", self.theme)
        return self.chunks[-1].get("theme", self.theme)

    def theme_at(self, x):
        return self.get_theme_at(x)

    def update(self, camera_x, keep_behind=False):
        while self.total_width < camera_x + W * CHUNK_AHEAD:
            self._append_random_chunk()

        if keep_behind:
            # Backtracking is allowed, so never drop generated chunks: the
            # player can walk back and still find solid ground and pickups.
            return

        remove_threshold = camera_x - W * CHUNK_BEHIND
        while len(self.chunks) > 2 and (
            self.chunks[0]["start_x"] + self.chunks[0]["template"]["width"] < remove_threshold
        ):
            self.chunks.pop(0)

    def get_all_platforms(self):
        out = []
        for chunk in self.chunks:
            out.extend(chunk["platforms"])
        return out

    def get_all_ground_segments(self):
        out = []
        for chunk in self.chunks:
            out.extend(chunk["ground_segments"])
        return out

    def get_all_enemies(self):
        out = []
        for chunk in self.chunks:
            out.extend(chunk["enemies"])
        return out

    def get_all_gems(self):
        out = []
        for chunk in self.chunks:
            out.extend(chunk["gems"])
        return out

    def get_all_apples(self):
        out = []
        for chunk in self.chunks:
            out.extend(chunk["apples"])
        return out

    def get_all_hearts(self):
        out = []
        for chunk in self.chunks:
            out.extend(chunk["hearts"])
        return out

    def get_all_spikes(self):
        out = []
        for chunk in self.chunks:
            out.extend(chunk["spikes"])
        return out

    def get_last_safe_x(self):
        return self.last_safe_x

    def get_chunk_count(self):
        return len(self.chunks)

    def get_difficulty(self):
        return calculate_difficulty(self.distance_traveled)

    def add_distance(self, dx):
        if dx > 0:
            self.distance_traveled += dx

    def add_gem(self):
        self.gems_collected += 1

    def add_kill(self):
        self.kills += 1

    def calculate_score(self, gems=None, kills=None):
        gems = self.gems_collected if gems is None else gems
        kills = self.kills if kills is None else kills
        return int(self.distance_traveled) + gems * 25 + kills * 50

    def get_debug_info(self):
        return {
            "seed": self.seed,
            "theme": self.theme,
            "theme_label": theme_label(self.theme),
            "chunks": len(self.chunks),
            "total_width": self.total_width,
            "distance": self.distance_traveled,
            "difficulty": self.get_difficulty(),
            "gems": self.gems_collected,
            "kills": self.kills,
            "score": self.calculate_score(),
            "last_safe_x": self.last_safe_x,
        }
