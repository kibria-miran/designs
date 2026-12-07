"""
anim.py — Animation registry, AnimState class and effect helpers.
"""

ANIM = {
    "hero": {
        "idle":    (4, 10), "run":     (6,  5), "jump":    (2, 8), "fall":   (2, 8),
        "land":    (2,  5), "attack1": (5,  4), "attack2": (5, 4), "attack3": (6, 5),
        "charge":  (6,  5), "parry":   (3,  4), "roll":    (5, 3), "hurt":   (3, 5),
        "death":   (5,  8), "stealth": (3, 12),
    },
    "guard": {
        "idle":      (2, 20), "walk":      (4, 8), "telegraph": (2, 4),
        "attack":    (3,  3), "stagger":   (2, 5), "hurt":      (2, 4),
        "die":       (4,  6),
    },
    "bat": {
        "hover":   (4, 6), "dive":    (2, 4), "recover": (2, 8), "die": (3, 5),
    },
    "mage": {
        "idle":    (2, 20), "walk":    (4, 10), "charge": (4, 5), "fire":    (2, 4),
        "recover": (2,  8), "hurt":    (2,  4), "die":    (4, 6),
    },
    "archer": {
        "idle":    (2, 20), "walk":    (4, 10), "charge": (4, 6), "fire":    (2, 4),
        "recover": (2,  8), "hurt":    (2,  4), "die":    (4, 6),
    },
    "brute": {
        "idle":    (2, 20), "walk":    (4, 10), "telegraph": (2, 6),
        "attack":  (3,  4), "stagger": (2,  6), "hurt":      (2, 4), "die": (4, 6),
    },
    "boss": {
        "idle":    (4, 10), "charge":  (4, 5), "fire":      (2, 4),
        "teleport":(3,  5), "telegraph": (2, 5), "attack":  (3, 4),
        "stagger": (2,  6), "hurt":    (2, 4), "die":       (5, 8),
    },
}


class AnimState:
    __slots__ = ("name", "frame", "tick")

    def __init__(self, name, frame=0, tick=0):
        self.name  = name
        self.frame = frame
        self.tick  = tick

    def set(self, name):
        if self.name != name:
            self.name  = name
            self.frame = 0
            self.tick  = 0

    def update(self):
        for reg in ANIM.values():
            if self.name in reg:
                total, tpf = reg[self.name]
                self.tick += 1
                if self.tick >= tpf:
                    self.tick  = 0
                    self.frame = (self.frame + 1) % total
                return


def new_anim(name):
    return AnimState(name)


def spawn_effect(g, kind, x, y, **kw):
    g["effects"].append({
        "kind": kind, "x": x, "y": y, "t": 0,
        "life": kw.get("life", 30),
        **{k: v for k, v in kw.items() if k != "life"},
    })


def update_effects(g):
    for ef in g["effects"][:]:
        ef["t"] += 1
        if ef["t"] >= ef["life"]:
            g["effects"].remove(ef)
