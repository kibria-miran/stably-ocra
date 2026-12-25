"""Learning modes, enemy types and extra vocabulary levels."""
import math
import random

import pygame

MODES = ("classic", "articles", "reverse", "listening")
MODE_HELP = {
    "articles": "ARTICLES: type der/die/das + the noun",
    "reverse": "REVERSE: read the meaning, type the German (? reveals)",
    "listening": "LISTENING: type what you hear (SPACE repeats)",
}
# kind: (speed, hit points, points multiplier, colour)
ENEMIES = {
    "drone": (1.0, 1, 1, (72, 212, 245)),
    "dart": (1.35, 1, 2, (255, 160, 60)),
    "tank": (0.7, 2, 3, (110, 220, 130)),
    "ghost": (0.9, 1, 2, (180, 140, 255)),
}
BOSS_COLOR = (255, 90, 160)


def pick_enemy():
    return random.choices(list(ENEMIES), weights=(5, 2, 2, 2))[0]


def draw_enemy(surf, kind, x, y, t):
    """Small vector sprite centred at (x, y)."""
    x, y = int(x), int(y + math.sin(t * 5) * 2)
    col = BOSS_COLOR if kind == "boss" else ENEMIES[kind][3]
    dark = (20, 22, 36)
    if kind == "drone":
        pygame.draw.ellipse(surf, col, (x - 26, y - 4, 52, 18))
        pygame.draw.circle(surf, col, (x, y - 3), 11)
        for dx in (-14, 0, 14):
            pygame.draw.circle(surf, dark, (x + dx, y + 5), 3)
    elif kind == "dart":
        pygame.draw.polygon(surf, col, [(x, y + 16), (x - 22, y - 12), (x, y - 3), (x + 22, y - 12)])
        pygame.draw.circle(surf, dark, (x, y + 2), 4)
    elif kind == "tank":
        pygame.draw.rect(surf, col, (x - 24, y - 10, 48, 24), border_radius=6)
        pygame.draw.rect(surf, col, (x - 4, y + 10, 8, 12))
        for dx in (-12, 12):
            pygame.draw.rect(surf, dark, (x + dx - 5, y - 3, 10, 6))
    elif kind == "ghost":
        pygame.draw.circle(surf, col, (x, y - 2), 16)
        pygame.draw.rect(surf, col, (x - 16, y - 2, 32, 14))
        for dx in (-11, 0, 11):
            pygame.draw.circle(surf, col, (x + dx, y + 12), 5)
        for dx in (-6, 6):
            pygame.draw.circle(surf, dark, (x + dx, y - 3), 4)
    else:  # boss
        pygame.draw.polygon(surf, col, [(x - 30, y + 12), (x - 34, y - 16), (x - 14, y - 4), (x, y - 20),
                                        (x + 14, y - 4), (x + 34, y - 16), (x + 30, y + 12)])
        for dx in (-10, 10):
            pygame.draw.circle(surf, dark, (x + dx, y + 3), 5)


def _w(rows):
    return [(a, de, en, "", ur) for a, de, en, ur in (r.split("|") for r in rows.split(";"))]


EXTRA_LEVELS = [
    ("Travel", "At the station and airport",
     "der|Bahnhof|station|station;der|Flughafen|airport|hawai adda;der|Zug|train|rail gari;die|Fahrkarte|ticket|ticket;"
     "der|Koffer|suitcase|bag;die|Reise|journey|safar;der|Pass|passport|passport;die|Karte|map|naqsha;|links|left|bayen;|rechts|right|dayen"),
    ("Shopping", "Buying things",
     "das|Geld|money|paisa;der|Preis|price|qeemat;der|Laden|shop|dukaan;die|Kasse|checkout|counter;die|Tasche|bag|thaila;"
     "|kaufen|to buy|khareedna;|bezahlen|to pay|ada karna;|teuer|expensive|mehnga;|billig|cheap|sasta;|offen|open|khula"),
    ("Work", "Jobs and the office",
     "die|Arbeit|work|kaam;der|Chef|boss|afsar;das|Büro|office|daftar;der|Vertrag|contract|muahida;der|Termin|appointment|mulaqat ka waqt;"
     "die|Stelle|job position|naukri;die|Pause|break|waqfa;|arbeiten|to work|kaam karna;|verdienen|to earn|kamana;|bewerben|to apply|darkhwast dena"),
    ("Game Dev", "Words for your craft",
     "das|Spiel|game|khel;der|Spieler|player|khiladi;der|Feind|enemy|dushman;die|Ebene|level|darja;das|Bild|image|tasveer;"
     "der|Ton|sound|awaz;der|Fehler|error|ghalti;|springen|to jump|chalang lagana;|schießen|to shoot|goli chalana;|gewinnen|to win|jeetna"),
    ("Weather", "Sky and seasons",
     "das|Wetter|weather|mausam;die|Sonne|sun|suraj;der|Regen|rain|barish;der|Schnee|snow|barf;die|Wolke|cloud|badal;"
     "der|Wind|wind|hawa;der|Sommer|summer|garmi;der|Winter|winter|sardi;|warm|warm|garam;|kalt|cold|thanda"),
]
