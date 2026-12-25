"""Visual palette, dynamic background themes, and animated sky/weather renderer."""
import math
import random
import pygame
import config

# Core Dracula-inspired UI colors
BG_DARK = (16, 18, 28)
PANEL_BG = (26, 30, 46, 224)
PANEL_SOLID = (26, 30, 46)
PANEL_ALT = (34, 39, 60)
BORDER = (68, 76, 110)
BORDER_LIGHT = (98, 114, 164)

TEXT = (242, 244, 250)
TEXT_DIM = (158, 168, 198)
TEXT_MUTED = (112, 122, 152)

GOLD = (250, 210, 88)
GREEN = (80, 240, 150)
GREEN_DARK = (28, 92, 62)
CYAN = (102, 224, 255)
PINK = (255, 118, 188)
PURPLE = (182, 140, 255)
ORANGE = (255, 174, 92)
RED = (255, 92, 110)
RED_DARK = (110, 28, 42)

ARTICLE_COLORS = {
    "der": (96, 190, 255),
    "die": (255, 128, 190),
    "das": (96, 232, 156),
}

# Smooth twilight themes that shift every BG_EVERY kills
SKY_THEMES = [
    {"name": "Midnight", "top": (13, 16, 32), "mid": (24, 30, 58), "bot": (38, 42, 74), "accent": CYAN},
    {"name": "Aurora",   "top": (10, 24, 36), "mid": (18, 46, 62), "bot": (26, 64, 72), "accent": GREEN},
    {"name": "Dusk",     "top": (24, 14, 38), "mid": (52, 24, 58), "bot": (78, 36, 68), "accent": PINK},
    {"name": "Matrix",   "top": (2, 14, 8), "mid": (6, 40, 22), "bot": (10, 66, 34), "accent": (80, 255, 140)},
    {"name": "Sunset",   "top": (48, 18, 60), "mid": (130, 46, 80), "bot": (190, 92, 60), "accent": (255, 190, 90)},
    {"name": "Aurora",   "top": (6, 16, 34), "mid": (14, 70, 80), "bot": (60, 40, 100), "accent": (110, 250, 210)},
    {"name": "Ocean",    "top": (4, 26, 48), "mid": (8, 66, 100), "bot": (14, 104, 126), "accent": (90, 200, 255)},
    {"name": "Amber",    "top": (22, 18, 30), "mid": (46, 32, 42), "bot": (68, 44, 48), "accent": ORANGE},
    {"name": "Cobalt",   "top": (10, 18, 40), "mid": (20, 38, 78), "bot": (34, 56, 98), "accent": PURPLE},
    {"name": "Crimson",  "top": (24, 10, 24), "mid": (54, 18, 36), "bot": (72, 28, 44), "accent": RED},
    {"name": "Forest",   "top": (8, 22, 18), "mid": (18, 46, 34), "bot": (34, 70, 46), "accent": GREEN},
    {"name": "Ocean",    "top": (4, 16, 34), "mid": (8, 44, 68), "bot": (14, 76, 94), "accent": CYAN},
    {"name": "Sakura",   "top": (38, 20, 40), "mid": (82, 40, 70), "bot": (120, 60, 88), "accent": PINK},
    {"name": "Desert",   "top": (38, 24, 26), "mid": (84, 50, 36), "bot": (122, 80, 44), "accent": GOLD},
    {"name": "Matrix",   "top": (0, 8, 4), "mid": (2, 24, 12), "bot": (4, 44, 20), "accent": GREEN},
    {"name": "Nebula",   "top": (20, 8, 42), "mid": (48, 18, 86), "bot": (80, 30, 100), "accent": PURPLE},
]


def lerp_color(a, b, t):
    t = max(0.0, min(1.0, t))
    return (
        int(a[0] + (b[0] - a[0]) * t),
        int(a[1] + (b[1] - a[1]) * t),
        int(a[2] + (b[2] - a[2]) * t),
    )


class Backdrop:
    """Animated cosmic sky with smooth gradient caching, stars, hills, and weather."""

    def __init__(self, width=1280, height=760):
        self.w = width
        self.h = height
        self.rng = random.Random(42)
        self.stars = []
        self.clouds = []
        self.drops = []
        self.flakes = []
        self._grad_cache = {}
        self._glow = None
        self._theme_idx = 0
        self._theme_blend = 1.0
        self._prev_theme = SKY_THEMES[0]
        self._cur_theme = SKY_THEMES[0]
        self.t = 0.0
        self.resize(width, height)

    def resize(self, width, height):
        self.w = max(1, width)
        self.h = max(1, height)
        self._grad_cache.clear()
        rng = random.Random(101)
        self.stars = [
            (rng.random(), rng.random() * 0.78, rng.uniform(0.9, 2.4), rng.uniform(0.0, 6.28), rng.uniform(0.8, 2.6))
            for _ in range(95)
        ]
        self.clouds = [
            [rng.uniform(-0.2, 1.2), rng.uniform(0.08, 0.36), rng.uniform(120, 240), rng.uniform(26, 48), rng.uniform(0.004, 0.012)]
            for _ in range(6)
        ]
        self.drops = [
            [rng.random(), rng.random(), rng.uniform(0.55, 1.1), rng.uniform(12, 22)]
            for _ in range(55)
        ]
        self.flakes = [
            [rng.random(), rng.random(), rng.uniform(0.06, 0.14), rng.uniform(1.6, 3.6), rng.uniform(0.0, 6.28)]
            for _ in range(42)
        ]

    def set_theme(self, idx):
        idx = idx % len(SKY_THEMES)
        if idx != self._theme_idx:
            self._prev_theme = self._current_colors()
            self._theme_idx = idx
            self._cur_theme = SKY_THEMES[idx]
            self._theme_blend = 0.0

    def _current_colors(self):
        b = self._theme_blend
        return {
            "top": lerp_color(self._prev_theme["top"], self._cur_theme["top"], b),
            "mid": lerp_color(self._prev_theme["mid"], self._cur_theme["mid"], b),
            "bot": lerp_color(self._prev_theme["bot"], self._cur_theme["bot"], b),
            "accent": lerp_color(self._prev_theme["accent"], self._cur_theme["accent"], b),
        }

    def update(self, dt):
        self.t += dt
        if self._theme_blend < 1.0:
            self._theme_blend = min(1.0, self._theme_blend + dt * 0.45)
        for c in self.clouds:
            c[0] += c[4] * dt
            if c[0] > 1.25:
                c[0] = -0.25
        for d in self.drops:
            d[1] += d[2] * dt
            d[0] -= d[2] * 0.16 * dt
            if d[1] > 1.05 or d[0] < -0.05:
                d[1] = -0.04
                d[0] = random.random() * 1.15
        for f in self.flakes:
            f[1] += f[2] * dt
            f[0] += math.sin(self.t * 0.9 + f[4]) * 0.015 * dt
            if f[1] > 1.05:
                f[1] = -0.03
                f[0] = random.random()

    def _get_gradient_surface(self, top, mid, bot):
        # Quantize slightly so theme transitions stay fast and smooth
        key = (
            self.w, self.h,
            top[0] >> 2, top[1] >> 2, top[2] >> 2,
            mid[0] >> 2, mid[1] >> 2, mid[2] >> 2,
            bot[0] >> 2, bot[1] >> 2, bot[2] >> 2,
        )
        surf = self._grad_cache.get(key)
        if surf is not None:
            return surf
        if len(self._grad_cache) > 12:
            self._grad_cache.clear()
        surf = pygame.Surface((self.w, self.h))
        split = int(self.h * 0.58)
        for y in range(self.h):
            if y < split:
                col = lerp_color(top, mid, y / max(1, split))
            else:
                col = lerp_color(mid, bot, (y - split) / max(1, self.h - split))
            pygame.draw.line(surf, col, (0, y), (self.w, y))
        self._grad_cache[key] = surf
        return surf

    def draw(self, surface, weather=True, deck_y=None):
        cols = self._current_colors()
        surface.blit(self._get_gradient_surface(cols["top"], cols["mid"], cols["bot"]), (0, 0))

        # Subtle radial glow near bottom horizon
        glow_h = min(260, int(self.h * 0.34))
        acc = cols["accent"]
        gkey = (self.w, glow_h, acc[0] >> 2, acc[1] >> 2, acc[2] >> 2)
        glow = self._glow[1] if self._glow and self._glow[0] == gkey else None
        fresh = glow is None
        if fresh:
            glow = pygame.Surface((self.w, glow_h), pygame.SRCALPHA)
            self._glow = (gkey, glow)
        for i in range(6 if fresh else 0):
            alpha = int(14 - i * 2)
            r = int(self.w * (0.20 + i * 0.08))
            pygame.draw.ellipse(glow, (acc[0], acc[1], acc[2], alpha), (self.w // 2 - r, glow_h - 40 - i * 22, r * 2, 120 + i * 32))
        surface.blit(glow, (0, self.h - glow_h))

        # Twinkling starfield
        for sx, sy, rad, phase, speed in self.stars:
            tw = 0.45 + 0.55 * (0.5 + 0.5 * math.sin(self.t * speed + phase))
            bright = int(150 + 100 * tw)
            col = (bright, bright, min(255, bright + 18))
            px, py = int(sx * self.w), int(sy * self.h)
            if rad < 1.5:
                surface.fill(col, (px, py, 2, 2))
            else:
                pygame.draw.circle(surface, col, (px, py), int(rad))

        # Subtle weather cycle: clear -> cloudy -> rain -> snow
        if weather:
            cycle = float(config.CONFIG.get("weather_cycle", 40.0))
            phase_idx = int(self.t / max(5.0, cycle)) % 4
            if phase_idx in (1, 2):
                cloud_surf = pygame.Surface((self.w, int(self.h * 0.45)), pygame.SRCALPHA)
                c_alpha = 20 if phase_idx == 1 else 30
                for cx, cy, cw, ch, _ in self.clouds:
                    x = int(cx * self.w - cw / 2)
                    y = int(cy * self.h)
                    pygame.draw.ellipse(cloud_surf, (200, 214, 240, c_alpha), (x, y, int(cw), int(ch)))
                    pygame.draw.ellipse(cloud_surf, (200, 214, 240, c_alpha), (x + int(cw * 0.25), y - int(ch * 0.35), int(cw * 0.55), int(ch * 0.9)))
                surface.blit(cloud_surf, (0, 0))
            if phase_idx == 2:
                rain_surf = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
                for dx, dy, _, length in self.drops:
                    x = int(dx * self.w)
                    y = int(dy * self.h)
                    pygame.draw.line(rain_surf, (150, 195, 255, 58), (x, y), (x - 3, y + int(length)), 1)
                surface.blit(rain_surf, (0, 0))
            elif phase_idx == 3:
                snow_surf = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
                for fx, fy, _, rad, _ in self.flakes:
                    pygame.draw.circle(snow_surf, (232, 240, 255, 110), (int(fx * self.w), int(fy * self.h)), max(1, int(rad)))
                surface.blit(snow_surf, (0, 0))

        # Distant silhouette hills near horizon
        base_y = deck_y if deck_y is not None else self.h - 46
        hill_col = lerp_color(cols["top"], (10, 12, 20), 0.5)
        pts = [(0, self.h)]
        steps = 28
        for i in range(steps + 1):
            frac = i / steps
            x = int(frac * self.w)
            h_off = (
                26 * math.sin(frac * math.pi * 2.1 + 0.4)
                + 14 * math.sin(frac * math.pi * 5.2 + 1.7)
                + 28
            )
            pts.append((x, int(base_y - h_off)))
        pts.append((self.w, self.h))
        pygame.draw.polygon(surface, hill_col, pts)

        # Subtle grid lines on the lower deck for depth
        if deck_y is not None:
            pygame.draw.rect(surface, (14, 16, 26), (0, deck_y, self.w, self.h - deck_y))
            pygame.draw.line(surface, lerp_color(BORDER, cols["accent"], 0.35), (0, deck_y), (self.w, deck_y), 2)
