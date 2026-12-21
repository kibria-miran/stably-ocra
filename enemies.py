"""Enemy types for words mode (never used in recall boss rounds)."""
import math
import random

# kind: (label, colour, fall speed, score multiplier, unlock after N kills)
TYPES = {
    "racer": ("RACER  x2", (255, 120, 70), 1.45, 2, 3),
    "drifter": ("DRIFTER  x2", (90, 230, 220), 0.95, 2, 7),
    "tank": ("TANK  x3 · type twice", (190, 200, 215), 0.60, 3, 12),
}


def assign(wd, kills):
    pool = [k for k, v in TYPES.items() if kills >= v[4]]
    if pool and random.random() < 0.35:
        wd.enemy = random.choice(pool)
        wd.shield = 1 if wd.enemy == "tank" else 0


def speed(wd):
    return TYPES[wd.enemy][2] if wd.enemy else 1.0


def score_mult(wd):
    return TYPES[wd.enemy][3] if wd.enemy else 1


def move(wd, dt, win_w):
    if wd.enemy == "drifter":
        wd.phase += dt * 1.8
        wd.x += math.cos(wd.phase) * 110 * dt
