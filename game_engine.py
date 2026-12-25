"""Pixel-space game engine for Wortfall Pygame GUI.

Preserves all learning logic from wortfall.py:
- Umlaut folding (a/o/u for ä/ö/ü, ss for ß)
- Sequence numbering (#1 = lowest word)
- Words mode: 5-word learning batch -> same 5-word RECALL boss round -> endless loop
- Sentences mode: Merkhilfe overlay (?) and post-kill sound-alike reminder
- Shared progress persistence in ~/.wortfall/progress.json & levels_done.json
"""
import json
import math
import os
import random
import re
import time

import audio
import config
import enemies
import extras
import levels as lvlmod
import mnemonics
import review
import sfx
import theme
import ui_widgets as ui

MAP = {"ä": "a", "ö": "o", "ü": "u", "ß": "ss"}
BOSS_EVERY = 5
BOSS_SPEED = 0.50   # slower fall speed when guessing the German word from memory
RETRY_AFTER = 3
BATCH_SIZE = 5
BG_EVERY = 20
BASE_ROWS_PER_SEC = 1.45
VIRTUAL_ROWS = 22.0   # maps terminal vertical pacing smoothly to any window height

SECTION_ORDER = ("words", "sentences")
SECTION_TITLES = {"words": "WORDS", "sentences": "SENTENCES"}


def norm(s):
    return "".join(MAP.get(c, c) for c in s.lower())


def keyof(s):
    return re.sub(r"[^a-z0-9]", "", norm(s))


MNEMONICS = {keyof(s[0]): s for s in mnemonics.SENTENCES}


def _progress_path():
    return config.APP_DIR / "progress.json"


def _done_path():
    return config.APP_DIR / "levels_done.json"


def load_progress():
    try:
        with open(_progress_path(), encoding="utf-8") as f:
            d = json.load(f)
        return {str(k): int(v) for k, v in d.items()} if isinstance(d, dict) else {}
    except (OSError, ValueError, TypeError, AttributeError):
        return {}


def load_done():
    try:
        with open(_done_path(), encoding="utf-8") as f:
            d = json.load(f)
        return {str(k) for k in d} if isinstance(d, list) else set()
    except (OSError, ValueError, TypeError):
        return set()


MASTERY = load_progress()
DONE = load_done()


def save_progress():
    review.save()
    try:
        config.APP_DIR.mkdir(parents=True, exist_ok=True)
        tmp = _progress_path().with_name("progress.json.tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(MASTERY, f, ensure_ascii=False)
        os.replace(tmp, _progress_path())
    except OSError:
        pass


def mark_done(key):
    DONE.add(key)
    try:
        config.APP_DIR.mkdir(parents=True, exist_ok=True)
        with open(_done_path(), "w", encoding="utf-8") as f:
            json.dump(sorted(DONE), f)
    except OSError:
        pass


class FallingWord:
    def __init__(self, entry, recall=False):
        self.art, self.de, self.en, self.ur_script, self.ur_roman = entry
        self.recall = recall
        self.enemy = None
        self.shield = 0
        self.phase = 0.0
        self.revealed = False
        self.boss = False
        self.key = keyof(self.de)
        self.typed = 0
        self.x = 0.0   # center x in pixels
        self.y = 0.0   # center y in pixels
        self.w = 220
        self.h = 74
        self.dying = False
        self.seq = 0
        self.spawn_t = time.time()
        self.err_flash = 0.0
        self.slipped = False
        self.lead = 0
        self.listen = False
        self.accent = theme.CYAN
        self.is_sentence = len(self.de) > 18 or " " in self.de

    def urdu_text(self, use_script=False):
        if use_script:
            return self.ur_script or self.ur_roman
        return self.ur_roman or self.ur_script

    def typed_chars(self):
        used, n = self.lead, 0
        for ch in self.de:
            step = len(keyof(ch))
            if used + step > self.typed:
                break
            used += step
            n += 1
        return n

    def as_entry(self):
        return (self.art, self.de, self.en, self.ur_script, self.ur_roman)


def measure_word_card(wd, use_script=False, max_card_w=640):
    """Compute crisp pixel dimensions for a falling word or sentence card."""
    de_size = 22 if wd.is_sentence else 28
    if len(wd.de) > 30:
        de_size = 19
    de_font = ui.get_font(de_size, bold=True)
    meta_font = ui.get_font(15, bold=False)
    art_font = ui.get_font(14, bold=True)

    de_text = wd.de
    art_w = (art_font.size(wd.art)[0] + 18) if wd.art else 0
    seq_w = 34
    de_w = de_font.size(de_text)[0]
    row1_w = seq_w + art_w + de_w + 28

    ur = wd.urdu_text(use_script)
    en_w = meta_font.size(wd.en)[0]
    ur_w = 0
    if ur:
        if use_script and ui.has_arabic_chars(ur):
            ur_surf = ui.render_urdu_surface(ur, 18, theme.GOLD, nastaliq=False)
            ur_w = ur_surf.get_width() + 26
        else:
            ur_w = meta_font.size(ur)[0] + 22
    row2_w = en_w + (16 + ur_w if ur else 0) + 28

    wd.w = min(max_card_w, max(190, row1_w, row2_w) + 16)
    wd.h = 84 if (use_script and ur and ui.has_arabic_chars(ur)) else 76
    return de_size


def new_level_game(section, num, meta=None):
    meta = meta or lvlmod.SECTIONS[section][num]
    return {
        "section": section,
        "category": "sentences" if section == "sentences" else f"level{num}",
        "level_num": num,
        "level_key": f"{section}:{num}",
        "level_meta": meta,
        "pool": list(meta["items"]),
        "pool_index": 0,
        "level_seen": set(),
        "level_total": len({keyof(e[1]) for e in meta["items"]}),
        "mode": "classic",
        "keys_ok": 0,
        "keys_bad": 0,
        "active_t": 0.0,
        "session_weak": set(),
        "words": [],
        "bullets": [],
        "particles": [],
        "rings": [],
        "popups": [],
        "target": None,
        "score": 0,
        "killed": 0,
        "missed": 0,
        "combo": 0,
        "best_combo": 0,
        "speed": float(meta["fall_speed_mult"]),
        "spawn_interval": float(meta["spawn_interval"]),
        "max_words": int(meta["max_words"]),
        "last_spawn": 0.0,
        "spawned": 0,
        "retry": [],
        "batch": [],
        "boss": None,
        "bosses": 0,
        "banner": None,      # (text, until, accent_color)
        "help": False,
        "paused": False,
        "paused_at": None,
        "cleared_once": False,
        "cannon_x": None,
        "aim_angle": -math.pi / 2,
        "flash": 0.0,
        "recoil": 0.0,
        "shake": 0.0,
        "last_autosave": time.time(),
    }


def _free(entry, live_keys):
    k = keyof(entry[1])
    return not any(x.startswith(k) or k.startswith(x) for x in live_keys)


def pick_entry(g, live_keys):
    for r in list(g["retry"]):
        if r[0] <= g["spawned"] and _free(r[1], live_keys):
            g["retry"].remove(r)
            return r[1]
    pool = g["pool"]
    idx = g.get("pool_index", 0)
    entry = pool[idx % len(pool)]
    for _ in range(len(pool)):
        entry = pool[idx % len(pool)]
        idx += 1
        if _free(entry, live_keys):
            break
    g["pool_index"] = idx
    return entry


def number_words(g):
    live = [w for w in g["words"] if not w.dying]
    live.sort(key=lambda w: (-w.y, w.x))
    for i, w in enumerate(live, 1):
        w.seq = i


def sequence_word(g):
    live = [w for w in g["words"] if not w.dying]
    if not live:
        return None
    return min(live, key=lambda w: (-w.y, w.x))


def start_boss(g, random_order=False, kind="batch"):
    seen = set()
    if kind == "all":
        picks = list(g["pool"])
        g["batch"] = []
        g["typed_words_in_cycle"] = set()
    else:
        picks = [e for e in g.get("batch", []) if not (e[1] in seen or seen.add(e[1]))]
        g["batch"] = []
        if not picks:
            picks = list(g["pool"][:BATCH_SIZE])
    if random_order:
        random.shuffle(picks)
    g["boss"] = {"hp": len(picks), "max": len(picks), "queue": list(picks), "kind": kind}
    if kind == "all":
        g["banner"] = ("FINAL GUESS ROUND!  All words shuffled — type from memory", time.time() + 4.5, theme.PINK)
    else:
        g["banner"] = ("RECALL!  Same 5 words in order — type from memory", time.time() + 4.0, theme.PINK)
    sfx.get_sfx().play("boss_start")


def end_boss(g, w, top_y):
    kind = g["boss"].get("kind", "batch") if g.get("boss") else "batch"
    g["boss"] = None
    g["bosses"] += 1
    g["batch"] = []
    if kind == "all":
        g["score"] += 300
        g["typed_words_in_cycle"] = set()
        random.shuffle(g["pool"])
        g["pool_index"] = 0
        g["banner"] = ("ALL GUESSED!  +300 bonus — repeating in random order", time.time() + 4.0, theme.GREEN)
        g["popups"].append({"x": w / 2, "y": top_y + 120, "text": "+300 CYCLE COMPLETE!", "color": theme.GOLD, "life": 1.6, "max_life": 1.6, "size": 28})
        sfx.get_sfx().play("level_clear")
    else:
        g["score"] += 100
        if len(g.get("typed_words_in_cycle", set())) >= g["level_total"]:
            # All words in the level have been typed & batch-recalled -> start full random guess round
            start_boss(g, random_order=True, kind="all")
            return
        g["banner"] = ("RECALL CLEARED!  +100 bonus — next 5 words", time.time() + 3.5, theme.GREEN)
        g["popups"].append({"x": w / 2, "y": top_y + 120, "text": "+100 RECALL CLEARED!", "color": theme.GOLD, "life": 1.4, "max_life": 1.4, "size": 26})
        sfx.get_sfx().play("boss_clear")


def place_word(g, wd, win_w, top_y, use_script):
    max_card_w = max(240, win_w - 64)
    measure_word_card(wd, use_script=use_script, max_card_w=max_card_w)
    half_w = wd.w / 2 + 24
    lo = int(half_w)
    hi = int(max(lo + 1, win_w - half_w))
    chosen_x = (lo + hi) / 2
    sent = g["section"] == "sentences"
    for _ in range(12):
        cand = random.randint(lo, hi)
        if sent or all(abs(o.x - cand) > (o.w + wd.w) * 0.45 or o.y > top_y + 120 for o in g["words"]):
            chosen_x = cand
            break
    wd.x = float(chosen_x)
    wd.y = float(top_y + wd.h / 2 + 44)
    wd.accent = random.choice([theme.CYAN, theme.PURPLE, theme.ORANGE, theme.GOLD, theme.PINK])
    g["words"].append(wd)
    return True


def spawn(g, win_w, top_y, use_script):
    sent = g["section"] == "sentences"
    live_words = [o for o in g["words"] if not o.dying]
    boss = g.get("boss")
    if boss:
        if live_words:
            return
        if not boss["queue"]:
            g["boss"] = None
        else:
            wd = FallingWord(boss["queue"].pop(0), recall=True)
            wd.boss = True
            place_word(g, wd, win_w, top_y, use_script)
            return
    # Words mode: keep one word on screen at a time for clean batch learning
    if not sent and live_words:
        return
    cap = 2 if g["level_num"] == 1 and sent else g.get("max_words", 3)
    if sent and len(live_words) >= cap:
        return
    if sent and any(o.y <= top_y + 130 for o in live_words):
        return
    live_keys = [o.key for o in live_words]
    entry = pick_entry(g, live_keys)
    wd = FallingWord(entry, recall=False)
    if not sent:
        enemies.assign(wd, g["killed"])
        if g["mode"] == "articles" and wd.art:
            wd.lead = len(keyof(wd.art))
            wd.key = keyof(wd.art) + wd.key
        elif g["mode"] == "reverse":
            wd.recall = True
        elif g["mode"] == "listening":
            wd.recall = wd.listen = True
            audio.get_speaker().speak(f"{wd.art} {wd.de}".strip())
    place_word(g, wd, win_w, top_y, use_script)
    g["spawned"] += 1


def spawn_explosion(g, x, y, color, hit=True, text=""):
    g["rings"].append({"x": x, "y": y, "r": 12.0, "max_r": 95.0 if hit else 65.0, "color": color, "life": 0.42, "max_life": 0.42})
    count = 26 if hit else 14
    for _ in range(count):
        ang = random.uniform(0, math.pi * 2)
        spd = random.uniform(90, 320) if hit else random.uniform(40, 140)
        g["particles"].append({
            "x": x + random.uniform(-35, 35),
            "y": y + random.uniform(-10, 10),
            "vx": math.cos(ang) * spd,
            "vy": math.sin(ang) * spd - (60 if hit else 20),
            "life": random.uniform(0.35, 0.78),
            "max_life": 0.78,
            "size": random.uniform(2.5, 6.0),
            "color": random.choice([color, theme.GOLD, theme.TEXT] if hit else [theme.RED, theme.ORANGE]),
        })
    if text:
        g["popups"].append({"x": x, "y": y - 16, "text": text, "color": color, "life": 0.95, "max_life": 0.95, "size": 22})


def handle_char(g, ch, deck_y):
    if not ch or len(ch) != 1 or not ch.isprintable() or ch == " ":
        return False
    c = keyof(ch)
    if not c:
        return False
    tgt = g["target"]
    if tgt is None or tgt.dying or tgt not in g["words"]:
        tgt = sequence_word(g)
        if tgt is None:
            g["combo"] = 0
            return False
        g["target"] = tgt
    if tgt.key[tgt.typed:].startswith(c):
        tgt.typed += len(c)
        g["keys_ok"] += 1
        g["combo"] += 1
        g["best_combo"] = max(g["best_combo"], g["combo"])
        if tgt.typed >= len(tgt.key) and tgt.shield:
            tgt.shield -= 1
            tgt.typed = 0
            g["popups"].append({"x": tgt.x, "y": tgt.y - 40, "text": "SHIELD BROKEN! type again", "color": theme.CYAN, "life": 1.0, "max_life": 1.0, "size": 22})
            sfx.get_sfx().play("hit")
        elif tgt.typed >= len(tgt.key):
            tgt.dying = True
            start_x = g["cannon_x"] if g["cannon_x"] is not None else tgt.x
            g["bullets"].append({
                "x": start_x,
                "y": float(deck_y - 34),
                "word": tgt,
                "trail": [],
                "color": theme.PINK if tgt.boss else theme.GOLD,
            })
            g["flash"] = 0.14
            g["recoil"] = 1.0
            g["target"] = None
            sfx.get_sfx().play("fire")
            if g["section"] == "sentences":
                mn = MNEMONICS.get(keyof(tgt.de))
                if mn:
                    reminder = "  ·  ".join(f"{de} ~ {sounds[0]}" for de, en, ur, sounds in mn[3])
                    g["banner"] = (reminder, time.time() + 6.0, theme.GOLD)
        else:
            sfx.get_sfx().play("type_ok")
        return True
    else:
        g["combo"] = 0
        tgt.err_flash = 0.25
        g["keys_bad"] += 1
        if not tgt.slipped:
            tgt.slipped = True
            review.bump(g, tgt, 1)
        g["shake"] = max(g["shake"], 3.5)
        sfx.get_sfx().play("type_err")
        return False


def reveal_current(g):
    tw = sequence_word(g)
    if tw is None:
        return False
    if tw.recall and not tw.revealed:
        tw.revealed = True
        review.bump(g, tw, 2)
        MASTERY[tw.key] = 0
    return True


def reset_target(g):
    if g["target"]:
        g["target"].typed = 0
        g["target"] = None


def update(g, dt, now, win_w, top_y, deck_y, use_script=False):
    if g["cannon_x"] is None:
        g["cannon_x"] = win_w / 2.0

    # Keep word cards sized properly if window resized or script toggled
    play_h = max(240, deck_y - top_y)
    sent = g["section"] == "sentences"
    g["active_t"] += dt

    # Auto-spawn
    interval = g["spawn_interval"]
    if not g["words"] and not g["bullets"]:
        # Keep words flowing smoothly with no long idle gap (normal or recall)
        if now - g["last_spawn"] > 0.45:
            typed_cnt = len(g.get("typed_words_in_cycle", set()))
            batch_ready = len(g.get("batch", [])) >= BOSS_EVERY or (typed_cnt >= g["level_total"] and len(g.get("batch", [])) > 0)
            if not (not sent and not g.get("boss") and batch_ready and not g.get("retry")):
                spawn(g, win_w, top_y, use_script)
                g["last_spawn"] = now
    elif now - g["last_spawn"] > interval:
        spawn(g, win_w, top_y, use_script)
        g["last_spawn"] = now

    px_per_sec = (play_h / VIRTUAL_ROWS) * BASE_ROWS_PER_SEC * g["speed"] * (0.52 if sent else 1.0)
    number_words(g)

    for wd in list(g["words"]):
        if wd.dying:
            continue
        wd.err_flash = max(0.0, wd.err_flash - dt)
        wd.y += px_per_sec * dt * (BOSS_SPEED if (wd.boss or wd.recall) else 1.0) * enemies.speed(wd)
        enemies.move(wd, dt, win_w)
        # Keep word inside window horizontally after resizes
        half_w = wd.w / 2 + 12
        wd.x = max(half_w, min(win_w - half_w, wd.x))
        if wd.y + wd.h / 2 >= deck_y - 6:
            g["words"].remove(wd)
            g["missed"] += 1
            review.bump(g, wd, 2)
            g["combo"] = 0
            if g["target"] is wd:
                g["target"] = None
            g["shake"] = max(g["shake"], 9.0)
            spawn_explosion(g, wd.x, deck_y - 16, theme.RED, hit=False, text="MISSED!")
            sfx.get_sfx().play("miss")
            entry = wd.as_entry()
            if wd.boss and g.get("boss"):
                g["boss"]["hp"] = min(g["boss"]["max"], g["boss"]["hp"] + 1)
                g["boss"]["queue"].append(entry)
                g["banner"] = (f"Recall again: {wd.de} = {wd.en}", time.time() + 4.5, theme.RED)
            elif not sent:
                MASTERY[wd.key] = 0
                if not any(r[1][1] == wd.de for r in g["retry"]):
                    g["retry"].append((g["spawned"] + RETRY_AFTER, entry))
                ur = wd.urdu_text(use_script)
                msg = f"Missed: {(wd.art + ' ') if wd.art else ''}{wd.de} = {wd.en}" + (f" = {ur}" if ur and not use_script else "")
                g["banner"] = (msg, time.time() + 5.0, theme.ORANGE)
            else:
                g["banner"] = (f"Missed: {wd.de} = {wd.en}", time.time() + 5.0, theme.ORANGE)

    # Cannon tracking
    aim_word = g["target"] if g["target"] is not None else (g["bullets"][0]["word"] if g["bullets"] else sequence_word(g))
    if aim_word is not None:
        aim_x = aim_word.x
        aim_y = aim_word.y
        step = max(520.0, win_w * 0.65) * dt
        dx = aim_x - g["cannon_x"]
        g["cannon_x"] += max(-step, min(step, dx))
        target_ang = math.atan2(aim_y - (deck_y - 18), aim_x - g["cannon_x"])
        target_ang = max(-math.pi + 0.35, min(-0.35, target_ang))
    else:
        target_ang = -math.pi / 2
    g["cannon_x"] = max(64.0, min(win_w - 64.0, g["cannon_x"]))
    g["aim_angle"] += (target_ang - g["aim_angle"]) * min(1.0, dt * 12.0)

    # Homing energy bolts
    bullet_speed = max(1200.0, play_h * 2.4)
    for b in list(g["bullets"]):
        wd = b["word"]
        dx = wd.x - b["x"]
        dy = wd.y - b["y"]
        dist = math.hypot(dx, dy)
        step = bullet_speed * dt
        b["trail"].append((b["x"], b["y"]))
        b["trail"] = b["trail"][-10:]
        if dist <= max(step, 24.0):
            if wd in g["words"]:
                g["words"].remove(wd)
            g["bullets"].remove(b)
            g["killed"] += 1
            if not wd.boss:
                g["batch"].append(wd.as_entry())
                g.setdefault("typed_words_in_cycle", set()).add(keyof(wd.de))
            recalled = wd.recall and not wd.revealed
            if recalled and not wd.slipped:
                review.bump(g, wd, -2)
            pts = len(wd.de) * 10 * (2 if recalled else 1) + g["combo"]
            pts *= enemies.score_mult(wd)
            g["score"] += pts
            if not sent:
                if recalled:
                    MASTERY[wd.key] = min(3, MASTERY.get(wd.key, 0) + 1)
                elif wd.revealed:
                    MASTERY[wd.key] = 0
                else:
                    MASTERY[wd.key] = max(MASTERY.get(wd.key, 0), 1)
            label = f"+{pts}  RECALL ×2!" if recalled else f"+{pts}"
            col = theme.PINK if wd.boss else theme.GREEN
            spawn_explosion(g, wd.x, wd.y, col, hit=True, text=label)
            g["shake"] = max(g["shake"], 5.5 if recalled else 3.2)
            sfx.get_sfx().play("recall_hit" if recalled else "hit")
            audio.get_speaker().speak((wd.art + " " + wd.de).strip())
            if wd.boss and g.get("boss"):
                g["boss"]["hp"] -= 1
                if g["boss"]["hp"] <= 0:
                    end_boss(g, win_w, top_y)
            if recalled or sent:
                g["level_seen"].add(keyof(wd.de))
        else:
            f = step / max(1e-5, dist)
            b["x"] += dx * f
            b["y"] += dy * f

    # Particles
    for p in list(g["particles"]):
        p["life"] -= dt
        if p["life"] <= 0:
            g["particles"].remove(p)
            continue
        p["vy"] += 380.0 * dt
        p["x"] += p["vx"] * dt
        p["y"] += p["vy"] * dt

    # Shockwave rings
    for r in list(g["rings"]):
        r["life"] -= dt
        if r["life"] <= 0:
            g["rings"].remove(r)
            continue
        frac = 1.0 - r["life"] / r["max_life"]
        r["r"] = 12.0 + (r["max_r"] - 12.0) * (1.0 - (1.0 - frac) ** 2)

    # Floating score popups
    for pop in list(g["popups"]):
        pop["life"] -= dt
        pop["y"] -= 54.0 * dt
        if pop["life"] <= 0:
            g["popups"].remove(pop)

    g["flash"] = max(0.0, g["flash"] - dt)
    g["recoil"] = max(0.0, g["recoil"] - dt * 6.0)
    g["shake"] = max(0.0, g["shake"] - dt * 28.0)

    # Trigger 5-word sequential Recall after every 5 words (or remaining words at end of level)
    typed_cnt = len(g.get("typed_words_in_cycle", set()))
    batch_len = len(g.get("batch", []))
    if (not sent and not g.get("boss")
            and (batch_len >= BOSS_EVERY or (typed_cnt >= g["level_total"] and batch_len > 0))
            and not g.get("retry")
            and not g["words"]
            and not g["bullets"]
            and len(g["pool"]) >= 1):
        start_boss(g, random_order=False, kind="batch")

    # Level cleared (endless loop just like wortfall.py)
    if len(g["level_seen"]) >= g["level_total"]:
        mark_done(g["level_key"])
        save_progress()
        g["level_seen"] = set()
        g["cleared_once"] = True
        g["banner"] = ("LEVEL CLEARED!  Saved to done — keep looping or press ESC", time.time() + 5.0, theme.GOLD)
        g["popups"].append({"x": win_w / 2, "y": top_y + play_h * 0.35, "text": "★ LEVEL CLEARED! ★", "color": theme.GOLD, "life": 2.0, "max_life": 2.0, "size": 34})
        sfx.get_sfx().play("level_clear")

    # Autosave every 30s
    if now - g["last_autosave"] >= config.CONFIG.get("autosave_seconds", 30):
        save_progress()
        g["last_autosave"] = now
