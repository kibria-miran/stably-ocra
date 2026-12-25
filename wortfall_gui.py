#!/usr/bin/env python3
"""Wortfall Pygame GUI — modern arcade typing game to learn German with English & Urdu.

Run:
    python3 wortfall_gui.py                 # default: Roman Urdu glosses
    python3 wortfall_gui.py --urdu-script   # Urdu script glosses (RTL HarfBuzz shaped)
"""
import json
import math
import random
import re
import sys
import time
from pathlib import Path

import pygame

import audio
import config
import enemies
import extras
import game_engine as eng
import levels as lvlmod
import mnemonics
import review
import sfx
import theme
import ui_widgets as ui

MIN_W, MIN_H = 920, 620
DEFAULT_W, DEFAULT_H = 1280, 760
HUD_H = 66
FOOTER_H = 44
DECK_PAD = 64  # height above footer where cannon sits

MNEM_PROG_FILE = config.APP_DIR / "mnemonics.json"


def _load_mnem_known(field="known"):
    try:
        with open(MNEM_PROG_FILE, encoding="utf-8") as f:
            return set(json.load(f).get(field, []))
    except (OSError, ValueError):
        return set()


def _save_mnem_known(known, field="known"):
    try:
        config.APP_DIR.mkdir(parents=True, exist_ok=True)
        try:
            with open(MNEM_PROG_FILE, encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            data = {}
        data[field] = sorted(known)
        with open(MNEM_PROG_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
    except OSError:
        pass


def _load_trainer_words():
    import word_store
    return word_store.trainer_words(limit=3000)


def _short_level_title(name):
    t = re.sub(r"^Level\s+\d+\s*[–—-]\s*", "", name).strip()
    return t


def _difficulty_dots(speed_mult):
    if speed_mult < 0.72:
        return 1
    if speed_mult < 0.90:
        return 2
    if speed_mult < 1.15:
        return 3
    if speed_mult < 1.45:
        return 4
    return 5


class WortfallApp:
    def __init__(self, use_urdu_script=False, headless=False):
        if headless:
            import os
            os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
            os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
        pygame.init()
        pygame.display.set_caption("Wortfall — German • English • Urdu")
        flags = pygame.RESIZABLE
        self.screen = pygame.display.set_mode((DEFAULT_W, DEFAULT_H), flags)
        self.w, self.h = self.screen.get_size()
        self.clock = pygame.time.Clock()
        self.backdrop = theme.Backdrop(self.w, self.h)
        self.use_urdu_script = use_urdu_script
        self.speaker = audio.get_speaker()
        self.sfx = sfx.get_sfx()

        # App state: "menu" | "play" | "trainer"
        self.state = "menu"
        self.last_result = ""
        self.report = None
        self.mode_idx = 0
        self.theme_choice = -1  # -1 = auto
        self.fullscreen = False
        import word_store as _ws
        self._filter_cats = list(_ws.CEFR_ORDER) + [
            c for c, cnt in _ws.categories(min_count=200)
            if c not in _ws.CEFR_ORDER
        ]
        self._filter_idx = 0

        # Menu state
        self.section_idx = 0
        self.selected_level = 0
        self.menu_page = 0
        self.menu_buttons = []
        self.level_cards = []   # [(rect, level_num)]

        # Play state
        self.g = None
        self.hud_buttons = []

        # Trainer state
        self.trainer_mode = "learn"      # "learn" | "quiz"
        self.trainer_scope = "sentences" # "sentences" | "words"
        self.trainer_idx = 0
        self.trainer_words = _load_trainer_words()
        self.trainer_known_sent = _load_mnem_known("known")
        self.trainer_known_word = _load_mnem_known("known_words")
        self.quiz_queue = []
        self.quiz_current = None
        self.quiz_input = ""
        self.quiz_peek = False
        self.quiz_feedback = None  # ("ok" | "err", message, de_text)
        self.trainer_buttons = []

        # Key repeat feels great for navigation & quiz backspace
        pygame.key.set_repeat(340, 42)
        self._init_quiz_queue()

    # ------------------------------------------------------------- layout math
    @property
    def top_y(self):
        return HUD_H + (42 if (self.g and self.g.get("boss")) else 0) + 12

    @property
    def deck_y(self):
        return self.h - FOOTER_H - 18

    def _layout_sections(self):
        return [(sec, sorted(lvlmod.SECTIONS[sec])) for sec in eng.SECTION_ORDER]

    def _current_section_and_nums(self):
        secs = self._layout_sections()
        return secs[self.section_idx]

    def _grid_spec(self):
        pad_x = max(28, int(self.w * 0.04))
        grid_top = 152
        dock_h = 104
        avail_w = self.w - pad_x * 2
        avail_h = max(180, self.h - grid_top - dock_h - 46)
        card_w = 220
        card_h = 84
        gap_x = 14
        gap_y = 14
        cols = max(2, min(6, (avail_w + gap_x) // (card_w + gap_x)))
        rows = max(2, min(4, (avail_h + gap_y) // (card_h + gap_y)))
        total_grid_w = cols * card_w + (cols - 1) * gap_x
        start_x = (self.w - total_grid_w) // 2
        return start_x, grid_top, card_w, card_h, gap_x, gap_y, cols, rows

    # ------------------------------------------------------------ transitions
    def start_level(self, section, num):
        self.sfx.play("ui_click")
        self.g = eng.new_level_game(section, num)
        self.g["last_spawn"] = time.time() - 0.35
        mode = extras.MODES[self.mode_idx]
        if section == "words":
            self.g["mode"] = mode
            if mode != "classic":
                self.g["banner"] = (extras.MODE_HELP[mode], time.time() + 6.0, theme.CYAN)
        self.g["cannon_x"] = self.w / 2.0
        self.state = "play"
        self.last_result = ""
        self._apply_theme()

    def _apply_theme(self):
        auto = (self.g["level_num"] - 1 + self.g["killed"] // eng.BG_EVERY) if self.g else 0
        self.backdrop.set_theme(auto if self.theme_choice < 0 else self.theme_choice)

    def _cycle(self, what):
        if what == "mode":
            self.mode_idx = (self.mode_idx + 1) % len(extras.MODES)
        else:
            self.theme_choice = (self.theme_choice + 2) % (len(theme.SKY_THEMES) + 1) - 1
            self._apply_theme()
        self.sfx.play("ui_click")

    def start_review(self):
        meta = review.review_meta()
        if meta is None:
            self.last_result = "No weak words yet. Play a level first."
            self.state = "menu"
            return
        self.sfx.play("ui_click")
        self.g = eng.new_level_game("words", 0, meta)
        self.g["cannon_x"] = self.w / 2.0
        self.state = "play"
        self.last_result = ""
        self._apply_theme()

    def return_to_menu(self):
        if self.g is not None:
            eng.save_progress()
            self.last_result = (
                f"Left {self.g['level_meta']['name']}  •  "
                f"Words {len(self.g['level_seen'])}/{self.g['level_total']}  •  "
                f"Score {self.g['score']}"
            )
            played = self.g["keys_ok"] + self.g["keys_bad"] + self.g["missed"]
            self.report = review.summary(self.g) if played else None
            self.g = None
        self.state = "report" if self.report else "menu"
        self._apply_theme()
        self.sfx.play("ui_click")

    def open_trainer(self, mode="learn", scope="sentences"):
        self.sfx.play("ui_click")
        self.trainer_mode = mode
        self.trainer_scope = scope
        self.trainer_idx = 0
        self.quiz_feedback = None
        self.quiz_peek = False
        self.quiz_input = ""
        if mode == "quiz":
            self._init_quiz_queue()
        elif scope == "sentences" and mnemonics.SENTENCES:
            self.speaker.speak(mnemonics.SENTENCES[0][0])
        elif scope == "words" and self.trainer_words:
            self.speaker.speak(re.sub(r"^(der|die|das)\s+", "", self.trainer_words[0][0]))
        self.state = "trainer"

    def _init_quiz_queue(self):
        if self.trainer_scope == "sentences":
            known = self.trainer_known_sent
            pool = [s for s in mnemonics.SENTENCES if s[0] not in known] or list(mnemonics.SENTENCES)
            random.shuffle(pool)
            self.quiz_queue = pool
        else:
            known = self.trainer_known_word
            pool = [w for w in self.trainer_words if w[0] not in known] or list(self.trainer_words)
            self.quiz_queue = random.sample(pool, min(12, len(pool))) if pool else []
        self._next_quiz_item()

    def _next_quiz_item(self):
        self.quiz_input = ""
        self.quiz_peek = False
        self.quiz_feedback = None
        if not self.quiz_queue:
            self._init_quiz_queue()
            return
        self.quiz_current = self.quiz_queue.pop(0)

    def _submit_quiz(self):
        if self.quiz_feedback is not None:
            self._next_quiz_item()
            return
        if self.quiz_current is None:
            return
        ans = self.quiz_input.strip()
        if not ans:
            return
        if self.trainer_scope == "sentences":
            de = self.quiz_current[0]
            ok = eng.keyof(ans) == eng.keyof(de)
            if ok:
                self.trainer_known_sent.add(de)
                _save_mnem_known(self.trainer_known_sent, "known")
                self.quiz_feedback = ("ok", "Richtig! Great memory.", de)
                self.sfx.play("recall_hit")
            else:
                self.quiz_queue.append(self.quiz_current)
                self.quiz_feedback = ("err", "Not quite — try again soon:", de)
                self.sfx.play("miss")
            self.speaker.speak(de)
        else:
            de = self.quiz_current[0]
            bare = re.sub(r"^(der|die|das)\s+", "", de)
            ok = eng.keyof(ans) in (eng.keyof(de), eng.keyof(bare))
            if ok:
                self.trainer_known_word.add(de)
                _save_mnem_known(self.trainer_known_word, "known_words")
                self.quiz_feedback = ("ok", "Richtig! Marked as known.", de)
                self.sfx.play("recall_hit")
            else:
                self.quiz_queue.append(self.quiz_current)
                self.quiz_feedback = ("err", "Not quite — see the German:", de)
                self.sfx.play("miss")
            self.speaker.speak(bare)

    def _toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen
        if self.fullscreen:
            self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            self.screen = pygame.display.set_mode((DEFAULT_W, DEFAULT_H), pygame.RESIZABLE)
        self.w, self.h = self.screen.get_size()
        self.backdrop.resize(self.w, self.h)
        self.sfx.play("ui_click")

    def start_category_batch(self, cat=None):
        import word_store as _ws
        if cat is None:
            cat = self._filter_cats[self._filter_idx]
        meta = lvlmod.build_category_level(cat, n=60)
        if meta is None:
            self.last_result = f"No words found for {cat}"
            return
        self.sfx.play("ui_click")
        self.g = eng.new_level_game("words", 0, meta)
        self.g["last_spawn"] = time.time() - 0.35
        mode = extras.MODES[self.mode_idx]
        self.g["mode"] = mode
        if mode != "classic":
            self.g["banner"] = (extras.MODE_HELP[mode], time.time() + 6.0, theme.CYAN)
        self.g["cannon_x"] = self.w / 2.0
        self.state = "play"
        label = _ws.CEFR_LABELS.get(cat, cat.replace("_", " ").title())
        self.last_result = f"Fresh batch: {label}"
        self._apply_theme()

    # ------------------------------------------------------------ main loop
    def run(self):
        running = True
        while running:
            dt = min(self.clock.tick(60) / 1000.0, 0.05)
            now = time.time()
            self.backdrop.update(dt)

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
                    self._toggle_fullscreen()
                elif event.type == pygame.VIDEORESIZE:
                    if not self.fullscreen:
                        self.w = max(MIN_W, event.w)
                        self.h = max(MIN_H, event.h)
                        self.screen = pygame.display.set_mode((self.w, self.h), pygame.RESIZABLE)
                        self.backdrop.resize(self.w, self.h)
                elif self.state == "menu":
                    running = self._handle_menu_event(event)
                elif self.state == "play":
                    self._handle_play_event(event)
                elif self.state == "trainer":
                    self._handle_trainer_event(event)
                elif self.state == "report":
                    self._handle_report_event(event)

            if self.state == "play" and self.g is not None and not self.g["help"] and not self.g.get("paused", False):
                eng.update(self.g, dt, now, self.w, self.top_y, self.deck_y, use_script=self.use_urdu_script)
                self._apply_theme()

            self.draw_frame(now)
            pygame.display.flip()

        eng.save_progress()
        self.speaker.stop()
        pygame.quit()

    def _handle_report_event(self, event):
        if event.type != pygame.KEYDOWN:
            return
        if event.key == pygame.K_r and review.WEAK:
            self.report = None
            self.start_review()
        elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_ESCAPE):
            self.report = None
            self.state = "menu"

    def _draw_report(self):
        r = self.report
        box = pygame.Rect(0, 0, 720, 500)
        box.center = (self.w // 2, self.h // 2)
        ui.draw_panel(self.screen, box, fill=(22, 26, 44, 248), border=theme.GOLD, radius=18, border_w=2)

        def line(text, y, size, color, bold=False):
            s = ui.get_font(size, bold=bold).render(text, True, color)
            self.screen.blit(s, s.get_rect(center=(box.centerx, box.y + y)))

        line("SESSION REPORT", 40, 28, theme.GOLD, True)
        line(f"Accuracy {r['accuracy']}%    Speed {r['wpm']} WPM    Score {r['score']}", 92, 20, theme.TEXT, True)
        line(f"Typed {r['killed']}    Missed {r['missed']}    Best combo {r['combo']}", 126, 16, theme.TEXT_DIM)
        line("Practise these" if r["words"] else "No weak words this round. Sehr gut!", 172, 16, theme.CYAN, True)
        for i, (art, de, en, _, roman) in enumerate(r["words"]):
            gloss = f"{en}  /  {roman}" if roman else en
            line(f"{art} {de}  =  {gloss}".strip(), 208 + i * 34, 18, theme.TEXT)
        keys = "R: review weak words    Enter: menu" if review.WEAK else "Enter: menu"
        line(keys, 466, 15, theme.GREEN, True)

    def draw_frame(self, now):
        mouse = pygame.mouse.get_pos()
        if self.state == "report":
            self.backdrop.draw(self.screen, weather=False, deck_y=None)
            self._draw_report()
        elif self.state == "menu":
            self.backdrop.draw(self.screen, weather=False, deck_y=None)
            self._draw_menu(mouse, now)
        elif self.state == "play":
            shake_x = shake_y = 0
            if self.g and self.g["shake"] > 0.3:
                mag = self.g["shake"]
                shake_x = int(random.uniform(-mag, mag))
                shake_y = int(random.uniform(-mag, mag))
            if shake_x or shake_y:
                canvas = pygame.Surface((self.w, self.h))
                target = self.screen
                self.screen = canvas
                self.backdrop.draw(self.screen, weather=True, deck_y=self.deck_y)
                self._draw_play(mouse, now)
                self.screen = target
                self.screen.fill(theme.BG_DARK)
                self.screen.blit(canvas, (shake_x, shake_y))
            else:
                self.backdrop.draw(self.screen, weather=True, deck_y=self.deck_y)
                self._draw_play(mouse, now)
        elif self.state == "trainer":
            self.backdrop.draw(self.screen, weather=False, deck_y=None)
            self._draw_trainer(mouse)

    # ------------------------------------------------------------ MENU events
    def _handle_menu_event(self, event):
        sec, nums = self._current_section_and_nums()
        _, _, _, _, _, _, cols, rows = self._grid_spec()
        page_size = cols * rows
        pages = max(1, (len(nums) + page_size - 1) // page_size)

        if event.type == pygame.KEYDOWN:
            k = event.key
            if k in (pygame.K_ESCAPE, pygame.K_q):
                return False
            elif k in (pygame.K_UP, pygame.K_k):
                if self.selected_level >= cols:
                    self.selected_level -= cols
                else:
                    self.section_idx = (self.section_idx - 1) % len(eng.SECTION_ORDER)
                    self.selected_level = 0
                self.menu_page = self.selected_level // page_size
                self.sfx.play("ui_move")
            elif k in (pygame.K_DOWN, pygame.K_j):
                if self.selected_level + cols < len(nums):
                    self.selected_level += cols
                else:
                    self.section_idx = (self.section_idx + 1) % len(eng.SECTION_ORDER)
                    self.selected_level = 0
                self.menu_page = self.selected_level // page_size
                self.sfx.play("ui_move")
            elif k in (pygame.K_LEFT, pygame.K_h):
                self.selected_level = (self.selected_level - 1) % len(nums)
                self.menu_page = self.selected_level // page_size
                self.sfx.play("ui_move")
            elif k in (pygame.K_RIGHT, pygame.K_l):
                self.selected_level = (self.selected_level + 1) % len(nums)
                self.menu_page = self.selected_level // page_size
                self.sfx.play("ui_move")
            elif k == pygame.K_TAB:
                self.section_idx = (self.section_idx + 1) % len(eng.SECTION_ORDER)
                self.selected_level = 0
                self.menu_page = 0
                self.sfx.play("ui_move")
            elif k in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self.start_level(sec, nums[self.selected_level])
            elif k == pygame.K_g:
                self._cycle("mode")
            elif k == pygame.K_t:
                self._cycle("theme")
            elif k == pygame.K_r:
                self.start_review()
            elif k == pygame.K_c:
                import word_store as _ws
                self._filter_idx = (self._filter_idx + 1) % len(self._filter_cats)
                cat = self._filter_cats[self._filter_idx]
                label = _ws.CEFR_LABELS.get(cat, cat.replace("_", " ").title())
                cnt = len(_ws.words_for_category(cat))
                self.last_result = f"Filter: {label} ({cnt:,} words)  •  Press N to play fresh batch"
                self.sfx.play("ui_move")
            elif k == pygame.K_n:
                self.start_category_batch()
            elif k == pygame.K_m:
                self.open_trainer("learn", "sentences")
            elif k == pygame.K_u:
                self.use_urdu_script = not self.use_urdu_script
                self.sfx.play("ui_click")
            elif k == pygame.K_F2:
                self.speaker.toggle()
        elif event.type == pygame.MOUSEWHEEL:
            if pages > 1:
                self.menu_page = max(0, min(pages - 1, self.menu_page - event.y))
                self.selected_level = min(len(nums) - 1, self.menu_page * page_size)
                self.sfx.play("ui_move")
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = event.pos
            for btn in self.menu_buttons:
                if btn.hit(pos):
                    self._trigger_menu_button(btn.tag)
                    return True
            for rect, idx in self.level_cards:
                if rect.collidepoint(pos):
                    if self.selected_level == idx:
                        self.start_level(sec, nums[idx])
                    else:
                        self.selected_level = idx
                        self.sfx.play("ui_move")
                    return True
        return True

    def _trigger_menu_button(self, tag):
        sec, nums = self._current_section_and_nums()
        _, _, _, _, _, _, cols, rows = self._grid_spec()
        page_size = cols * rows
        pages = max(1, (len(nums) + page_size - 1) // page_size)
        if tag == "tab_words":
            self.section_idx = 0
            self.selected_level = 0
            self.menu_page = 0
            self.sfx.play("ui_move")
        elif tag == "tab_sentences":
            self.section_idx = 1
            self.selected_level = 0
            self.menu_page = 0
            self.sfx.play("ui_move")
        elif tag == "toggle_script":
            self.use_urdu_script = not self.use_urdu_script
            self.sfx.play("ui_click")
        elif tag == "toggle_voice":
            self.speaker.toggle()
            self.sfx.play("ui_click")
        elif tag == "toggle_sfx":
            self.sfx.toggle()
            self.sfx.play("ui_click")
        elif tag in ("mode", "theme"):
            self._cycle(tag)
        elif tag == "filter_cat":
            import word_store as _ws
            self._filter_idx = (self._filter_idx + 1) % len(self._filter_cats)
            cat = self._filter_cats[self._filter_idx]
            label = _ws.CEFR_LABELS.get(cat, cat.replace("_", " ").title())
            cnt = len(_ws.words_for_category(cat))
            self.last_result = f"Filter: {label} ({cnt:,} words)  •  Press N to play fresh batch"
            self.sfx.play("ui_move")
        elif tag == "play_batch":
            self.start_category_batch()
        elif tag == "review":
            self.start_review()
        elif tag == "trainer":
            self.open_trainer("learn", "sentences")
        elif tag == "prev_page":
            self.menu_page = max(0, self.menu_page - 1)
            self.selected_level = self.menu_page * page_size
            self.sfx.play("ui_move")
        elif tag == "next_page":
            self.menu_page = min(pages - 1, self.menu_page + 1)
            self.selected_level = min(len(nums) - 1, self.menu_page * page_size)
            self.sfx.play("ui_move")
        elif tag == "play":
            self.start_level(sec, nums[self.selected_level])

    # ------------------------------------------------------------ MENU draw
    def _draw_menu(self, mouse, now):
        pad_x = max(28, int(self.w * 0.04))
        self.menu_buttons = []
        self.level_cards = []

        # Header brand
        import word_store as _ws
        title_s = ui.get_font(36, bold=True).render("WORTFALL", True, theme.GOLD)
        self.screen.blit(title_s, (pad_x, 20))
        sub_s = ui.get_font(14, bold=False).render(
            f"German  •  English  •  Urdu  •  {_ws.total_count():,} words", True, theme.TEXT_DIM
        )
        self.screen.blit(sub_s, (pad_x + 2, 62))
        # Glowing underline accent
        pygame.draw.rect(self.screen, theme.CYAN, (pad_x, 86, 86, 3), border_radius=2)
        pygame.draw.rect(self.screen, theme.GOLD, (pad_x + 92, 86, 28, 3), border_radius=2)

        # Header action pills (right aligned)
        rx = self.w - pad_x
        top_defs = [
            ("SFX " + ("ON" if self.sfx.enabled else "OFF"), "bolt", "toggle_sfx", 92, self.sfx.enabled, theme.GREEN),
            ("Voice" if self.speaker.enabled else "Muted", "sound_on" if self.speaker.enabled else "sound_off", "toggle_voice", 92, self.speaker.enabled, theme.CYAN),
            ("اردو Script" if self.use_urdu_script else "Roman Urdu", None, "toggle_script", 122, self.use_urdu_script, theme.GOLD),
            ("Merkhilfe", "book", "trainer", 124, False, theme.PURPLE),
            (f"Review {len(review.WEAK)}", None, "review", 106, bool(review.WEAK), theme.ORANGE),
        ]
        for label, icon, tag, bw, active, acol in top_defs:
            rx -= bw
            btn = ui.Button(
                (rx, 30, bw, 38),
                label=label,
                icon=icon,
                tag=tag,
                active=active,
                active_bg=(acol[0] // 4 + 18, acol[1] // 4 + 20, acol[2] // 4 + 28),
                active_border=acol,
                border=theme.BORDER,
                font_size=13,
                radius=19,
            )
            btn.draw(self.screen, mouse)
            self.menu_buttons.append(btn)
            rx -= 14

        # Section tabs
        secs = self._layout_sections()
        words_nums = secs[0][1]
        sents_nums = secs[1][1]
        words_done = sum(1 for n in words_nums if f"words:{n}" in eng.DONE)
        sents_done = sum(1 for n in sents_nums if f"sentences:{n}" in eng.DONE)
        tab_y = 102
        tw = 192
        tx = self.w // 2 - tw - 8
        for idx, (label, tag, is_act) in enumerate([
            (f"WORDS  {words_done}/{len(words_nums)}", "tab_words", self.section_idx == 0),
            (f"SENTENCES  {sents_done}/{len(sents_nums)}", "tab_sentences", self.section_idx == 1),
        ]):
            btn = ui.Button(
                (tx + idx * (tw + 16), tab_y, tw, 36),
                label=label,
                tag=tag,
                active=is_act,
                active_bg=(48, 56, 92),
                active_border=theme.GOLD,
                font_size=14,
                radius=18,
            )
            btn.draw(self.screen, mouse)
            self.menu_buttons.append(btn)

        tname = "Auto" if self.theme_choice < 0 else theme.SKY_THEMES[self.theme_choice]["name"]
        for bx, label, tag in ((pad_x, f"Mode: {extras.MODES[self.mode_idx].title()} (G)", "mode"),
                               (self.w - pad_x - 176, f"Theme: {tname} (T)", "theme")):
            btn = ui.Button((bx, tab_y, 176, 36), label=label, tag=tag, font_size=13, radius=18,
                            active=True, active_bg=(36, 60, 78), active_border=theme.CYAN)
            btn.draw(self.screen, mouse)
            self.menu_buttons.append(btn)

        # 109k word-pool filter pills (right below Mode / above level grid)
        cat = self._filter_cats[self._filter_idx]
        clabel = _ws.CEFR_LABELS.get(cat, cat.replace("_", " ").title())
        ccount = len(_ws.words_for_category(cat))
        pool_btn = ui.Button(
            (pad_x + 186, tab_y, 194, 36),
            label=f"Pool: {clabel} ({ccount:,}) [C]",
            tag="filter_cat",
            font_size=12,
            radius=18,
            active=True,
            active_bg=(46, 38, 72),
            active_border=theme.PURPLE,
        )
        pool_btn.draw(self.screen, mouse)
        self.menu_buttons.append(pool_btn)
        batch_btn = ui.Button(
            (self.w - pad_x - 176 - 140, tab_y, 130, 36),
            label="Fresh Batch (N)",
            tag="play_batch",
            font_size=12,
            radius=18,
            active=True,
            active_bg=(34, 66, 52),
            active_border=theme.GREEN,
        )
        batch_btn.draw(self.screen, mouse)
        self.menu_buttons.append(batch_btn)

        # Level card grid
        sec, nums = secs[self.section_idx]
        start_x, grid_top, card_w, card_h, gap_x, gap_y, cols, rows = self._grid_spec()
        page_size = cols * rows
        pages = max(1, (len(nums) + page_size - 1) // page_size)
        self.menu_page = max(0, min(pages - 1, self.menu_page))
        self.selected_level = max(0, min(len(nums) - 1, self.selected_level))
        page_start = self.menu_page * page_size
        visible = nums[page_start:page_start + page_size]

        for i, num in enumerate(visible):
            abs_idx = page_start + i
            r = i // cols
            c = i % cols
            rect = pygame.Rect(start_x + c * (card_w + gap_x), grid_top + r * (card_h + gap_y), card_w, card_h)
            self.level_cards.append((rect, abs_idx))
            meta = lvlmod.SECTIONS[sec][num]
            done = f"{sec}:{num}" in eng.DONE
            selected = abs_idx == self.selected_level
            hovered = rect.collidepoint(mouse)

            if selected:
                fill = (44, 52, 86, 240)
                border = theme.GREEN if done else theme.GOLD
                glow = (border[0], border[1], border[2], 70)
                bw = 2
            elif hovered:
                fill = (36, 42, 68, 235)
                border = theme.GREEN if done else theme.BORDER_LIGHT
                glow = (border[0], border[1], border[2], 32)
                bw = 2
            else:
                fill = (24, 28, 46, 212)
                border = (56, 128, 92) if done else (56, 64, 96)
                glow = None
                bw = 1

            lift = -3 if (hovered or selected) else 0
            draw_rect = rect.move(0, lift)
            ui.draw_panel(self.screen, draw_rect, fill=fill, border=border, radius=13, border_w=bw, shadow=True, glow=glow)

            # Level badge circle
            badge_col = theme.GREEN if done else (theme.GOLD if selected else theme.CYAN)
            badge_rect = pygame.Rect(draw_rect.x + 12, draw_rect.y + 12, 34, 34)
            pygame.draw.rect(self.screen, (badge_col[0] // 5 + 16, badge_col[1] // 5 + 18, badge_col[2] // 5 + 24), badge_rect, border_radius=9)
            pygame.draw.rect(self.screen, badge_col, badge_rect, width=1, border_radius=9)
            if done:
                ui.draw_icon(self.screen, "check", badge_rect.centerx, badge_rect.centery, size=16, color=theme.GREEN)
            else:
                ns = ui.get_font(15, bold=True).render(str(num), True, badge_col)
                self.screen.blit(ns, ns.get_rect(center=badge_rect.center))

            # Title (truncated cleanly)
            short_t = _short_level_title(meta["name"])
            t_font = ui.get_font(14, bold=True)
            max_tw = draw_rect.w - 66
            while t_font.size(short_t)[0] > max_tw and len(short_t) > 4:
                short_t = short_t[:-2].rstrip() + "…"
            ts = t_font.render(short_t, True, theme.TEXT)
            self.screen.blit(ts, (draw_rect.x + 56, draw_rect.y + 16))

            # Item count
            cnt_s = ui.get_font(12).render(f"{len(meta['items'])} items", True, theme.TEXT_DIM)
            self.screen.blit(cnt_s, (draw_rect.x + 56, draw_rect.y + 38))

            # Difficulty dots
            dots = _difficulty_dots(meta["fall_speed_mult"])
            dx = draw_rect.x + 14
            dy = draw_rect.bottom - 16
            for d in range(5):
                col = theme.ORANGE if d < dots else (52, 58, 84)
                pygame.draw.circle(self.screen, col, (dx + d * 10, dy), 3)
            spd_s = ui.get_mono(11, bold=True).render(f"{meta['fall_speed_mult']:.1f}×", True, theme.TEXT_MUTED)
            self.screen.blit(spd_s, spd_s.get_rect(midright=(draw_rect.right - 12, dy)))

        # Pagination bar if multiple pages
        pag_y = grid_top + rows * (card_h + gap_y) + 6
        if pages > 1:
            cx = self.w // 2
            prev_b = ui.Button((cx - 120, pag_y, 38, 30), icon="left", tag="prev_page", radius=15)
            next_b = ui.Button((cx + 82, pag_y, 38, 30), icon="right", tag="next_page", radius=15)
            prev_b.draw(self.screen, mouse)
            next_b.draw(self.screen, mouse)
            self.menu_buttons.extend([prev_b, next_b])
            p_lbl = ui.get_font(13, bold=True).render(f"Page {self.menu_page + 1} / {pages}", True, theme.TEXT_DIM)
            self.screen.blit(p_lbl, p_lbl.get_rect(center=(cx, pag_y + 15)))

        # Selected Level Preview Dock at bottom
        dock_w = min(self.w - pad_x * 2, 1080)
        dock_rect = pygame.Rect((self.w - dock_w) // 2, self.h - 102, dock_w, 82)
        ui.draw_panel(self.screen, dock_rect, fill=(22, 26, 44, 240), border=theme.BORDER_LIGHT, radius=16, border_w=1, shadow=True)

        sel_num = nums[self.selected_level]
        meta = lvlmod.SECTIONS[sec][sel_num]
        sel_done = f"{sec}:{sel_num}" in eng.DONE

        name_s = ui.get_font(20, bold=True).render(meta["name"], True, theme.TEXT)
        self.screen.blit(name_s, (dock_rect.x + 24, dock_rect.y + 14))
        if sel_done:
            pill = pygame.Rect(dock_rect.x + 34 + name_s.get_width(), dock_rect.y + 17, 74, 22)
            pygame.draw.rect(self.screen, theme.GREEN_DARK, pill, border_radius=11)
            pygame.draw.rect(self.screen, theme.GREEN, pill, width=1, border_radius=11)
            ds = ui.get_font(11, bold=True).render("DONE", True, theme.GREEN)
            self.screen.blit(ds, ds.get_rect(center=pill.center))

        desc_s = ui.get_font(14).render(
            f"{meta['description']}   •   {len(meta['items'])} items   •   {meta['fall_speed_mult']:.2f}× speed",
            True,
            theme.TEXT_DIM,
        )
        self.screen.blit(desc_s, (dock_rect.x + 24, dock_rect.y + 46))

        play_btn = ui.Button(
            (dock_rect.right - 166, dock_rect.centery - 24, 144, 48),
            label="PLAY",
            icon="play",
            tag="play",
            bg=(40, 156, 98),
            hover_bg=(56, 186, 118),
            border=theme.GREEN,
            fg=(12, 24, 18),
            font_size=17,
            radius=24,
        )
        play_btn.draw(self.screen, mouse)
        self.menu_buttons.append(play_btn)

        # Last session result toast
        if self.last_result:
            toast = ui.get_font(13, bold=True).render(self.last_result, True, theme.CYAN)
            t_rect = pygame.Rect(0, 0, toast.get_width() + 28, 28)
            t_rect.midbottom = (self.w // 2, dock_rect.top - 8)
            ui.draw_panel(self.screen, t_rect, fill=(24, 34, 54, 230), border=theme.CYAN, radius=14, shadow=False)
            self.screen.blit(toast, toast.get_rect(center=t_rect.center))
        else:
            hint = ui.get_font(12).render("Arrows navigate  •  Enter play  •  Tab section  •  R Review  •  M Merkhilfe  •  U Urdu script  •  Esc quit", True, theme.TEXT_MUTED)
            self.screen.blit(hint, hint.get_rect(midbottom=(self.w // 2, dock_rect.top - 8)))

    # ------------------------------------------------------------ PLAY events
    def _handle_play_event(self, event):
        g = self.g
        if g is None:
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if g["help"]:
                g["help"] = False
                self.sfx.play("ui_click")
                return
            for btn in self.hud_buttons:
                if btn.hit(event.pos):
                    self._trigger_hud_button(btn.tag)
                    return
            if g.get("paused", False):
                g["paused"] = False
                self.sfx.play("ui_click")
                return
        elif event.type == pygame.KEYDOWN:
            if g["help"]:
                g["help"] = False
                self.sfx.play("ui_click")
                return
            k = event.key
            if g.get("paused", False):
                if k in (pygame.K_ESCAPE, pygame.K_SPACE, pygame.K_RETURN, pygame.K_PAUSE, pygame.K_F1):
                    g["paused"] = False
                    self.sfx.play("ui_click")
                return
            if k == pygame.K_ESCAPE:
                self.return_to_menu()
            elif k in (pygame.K_PAUSE, pygame.K_F1):
                g["paused"] = True
                self.sfx.play("ui_click")
            elif k == pygame.K_TAB:
                eng.reset_target(g)
                self.sfx.play("ui_move")
            elif k == pygame.K_F2:
                self.speaker.toggle()
            elif k == pygame.K_F3:
                self.sfx.toggle()
            elif k == pygame.K_SPACE:
                for wd in g["words"]:
                    if wd.listen:
                        self.speaker.speak(f"{wd.art} {wd.de}".strip())
            elif event.unicode == "?":
                if eng.reveal_current(g):
                    g["help"] = True
                    self.sfx.play("ui_click")
            elif event.unicode in ("+", "="):
                g["speed"] = min(3.0, round(g["speed"] + 0.25, 2))
                self.sfx.play("ui_move")
            elif event.unicode in ("-", "_"):
                g["speed"] = max(0.25, round(g["speed"] - 0.25, 2))
                self.sfx.play("ui_move")
            elif event.unicode == "/":
                self.speaker.toggle()
            elif event.unicode:
                eng.handle_char(g, event.unicode, self.deck_y)

    def _trigger_hud_button(self, tag):
        g = self.g
        if tag == "menu":
            self.return_to_menu()
        elif tag == "spd_down":
            g["speed"] = max(0.25, round(g["speed"] - 0.25, 2))
            self.sfx.play("ui_move")
        elif tag == "spd_up":
            g["speed"] = min(3.0, round(g["speed"] + 0.25, 2))
            self.sfx.play("ui_move")
        elif tag == "voice":
            self.speaker.toggle()
            self.sfx.play("ui_click")
        elif tag == "sfx":
            self.sfx.toggle()
            self.sfx.play("ui_click")
        elif tag == "script":
            self.use_urdu_script = not self.use_urdu_script
            self.sfx.play("ui_click")
        elif tag == "help":
            if eng.reveal_current(g):
                g["help"] = True
                self.sfx.play("ui_click")
        elif tag == "pause":
            g["paused"] = not g.get("paused", False)
            self.sfx.play("ui_click")

    # ------------------------------------------------------------ PLAY draw
    def _draw_play(self, mouse, now):
        g = self.g
        if g is None:
            return
        self.hud_buttons = []

        # Danger zone glow near bottom deck when a word approaches
        danger_t = 0.0
        for wd in g["words"]:
            if not wd.dying:
                dist = self.deck_y - (wd.y + wd.h / 2)
                if dist < 170:
                    danger_t = max(danger_t, 1.0 - max(0.0, dist) / 170.0)
        if danger_t > 0:
            dz_h = 110
            dz = pygame.Surface((self.w, dz_h), pygame.SRCALPHA)
            alpha = int(110 * danger_t * (0.7 + 0.3 * math.sin(now * 9.0)))
            for i in range(dz_h):
                a = int(alpha * (i / dz_h) ** 1.6)
                pygame.draw.line(dz, (255, 62, 86, a), (0, i), (self.w, i))
            self.screen.blit(dz, (0, self.deck_y - dz_h))

        # Subtle aiming beam laser sight to active target
        tgt = g["target"] or eng.sequence_word(g)
        if tgt is not None and not tgt.dying and g["cannon_x"] is not None:
            cx, cy = g["cannon_x"], self.deck_y - 16
            ang = g["aim_angle"]
            bx = cx + math.cos(ang) * 34
            by = cy + math.sin(ang) * 34
            end = (tgt.x, tgt.y + tgt.h / 2 - 4)
            ox, oy = int(min(bx, end[0])) - 2, int(min(by, end[1])) - 2
            sight = pygame.Surface((int(abs(end[0] - bx)) + 5, int(abs(end[1] - by)) + 5), pygame.SRCALPHA)
            beam_col = theme.PINK if tgt.boss else theme.GOLD
            pygame.draw.line(sight, (beam_col[0], beam_col[1], beam_col[2], 32), (bx - ox, by - oy), (end[0] - ox, end[1] - oy), 2)
            self.screen.blit(sight, (ox, oy))

        # Falling words (keep dying target visible while energy bolt flies toward it)
        for wd in g["words"]:
            self._draw_word_card(wd, is_target=(wd is tgt or wd.dying), now=now)

        # Energy bolts + comet trails
        for b in g["bullets"]:
            col = b["color"]
            trail = b["trail"]
            for i, (tx, ty) in enumerate(trail):
                frac = (i + 1) / max(1, len(trail))
                rad = max(2, int(7 * frac))
                s = pygame.Surface((rad * 2 + 4, rad * 2 + 4), pygame.SRCALPHA)
                pygame.draw.circle(s, (col[0], col[1], col[2], int(150 * frac)), (rad + 2, rad + 2), rad)
                self.screen.blit(s, (int(tx) - rad - 2, int(ty) - rad - 2))
            bx, by = int(b["x"]), int(b["y"])
            pygame.draw.circle(self.screen, col, (bx, by), 9)
            pygame.draw.circle(self.screen, theme.TEXT, (bx, by), 4)

        # Shockwave rings
        for r in g["rings"]:
            frac = r["life"] / r["max_life"]
            alpha = int(220 * frac)
            rad = int(r["r"])
            rs = pygame.Surface((rad * 2 + 8, rad * 2 + 8), pygame.SRCALPHA)
            col = r["color"]
            pygame.draw.circle(rs, (col[0], col[1], col[2], alpha), (rad + 4, rad + 4), rad, width=max(1, int(4 * frac)))
            self.screen.blit(rs, (int(r["x"]) - rad - 4, int(r["y"]) - rad - 4))

        # Particles
        for p in g["particles"]:
            frac = max(0.0, min(1.0, p["life"] / p["max_life"]))
            rad = max(1, int(p["size"] * frac))
            pygame.draw.circle(self.screen, p["color"], (int(p["x"]), int(p["y"])), rad)

        # Cannon turret
        self._draw_cannon(g)

        # Floating score popups
        for pop in g["popups"]:
            frac = max(0.0, min(1.0, pop["life"] / pop["max_life"]))
            pf = ui.get_font(pop["size"], bold=True)
            ps = pf.render(pop["text"], True, pop["color"])
            ps.set_alpha(int(255 * min(1.0, frac * 1.4)))
            self.screen.blit(ps, ps.get_rect(center=(int(pop["x"]), int(pop["y"]))))

        # Top HUD bar
        self._draw_hud(mouse, now)

        # Boss recall bar
        boss = g.get("boss")
        if boss:
            bw = min(460, self.w - 80)
            brect = pygame.Rect((self.w - bw) // 2, HUD_H + 8, bw, 32)
            ui.draw_panel(self.screen, brect, fill=(58, 20, 42, 235), border=theme.PINK, radius=16, border_w=2, shadow=False, glow=(255, 118, 188, 55))
            lbl = ui.get_font(13, bold=True).render(f"RECALL  {boss['hp']}/{boss['max']}", True, theme.PINK)
            self.screen.blit(lbl, lbl.get_rect(midleft=(brect.x + 16, brect.centery)))
            pip_area_x = brect.x + 116
            pip_w = max(16, (brect.right - 18 - pip_area_x - (boss["max"] - 1) * 8) // max(1, boss["max"]))
            for i in range(boss["max"]):
                pr = pygame.Rect(pip_area_x + i * (pip_w + 8), brect.centery - 7, pip_w, 14)
                filled = i < boss["hp"]
                pygame.draw.rect(self.screen, theme.PINK if filled else (72, 32, 54), pr, border_radius=5)

        # Banner toast (Merkhilfe reminder / missed word / recall cleared)
        banner = g.get("banner")
        if banner and now < banner[1]:
            text, _, accent = banner
            bf = ui.get_font(14, bold=True)
            max_bw = self.w - 80
            while bf.size(text)[0] > max_bw - 32 and len(text) > 10:
                text = text[:-2].rstrip() + "…"
            ts = bf.render(text, True, theme.TEXT)
            by = HUD_H + (48 if boss else 10)
            brect = pygame.Rect(0, by, ts.get_width() + 34, 34)
            brect.centerx = self.w // 2
            ui.draw_panel(self.screen, brect, fill=(20, 24, 40, 238), border=accent, radius=17, border_w=2, shadow=True)
            self.screen.blit(ts, ts.get_rect(center=brect.center))

        # Bottom footer strip
        self._draw_footer(g)

        # Merkhilfe pause modal
        if g["help"]:
            self._draw_help_overlay(g)
        elif g.get("paused", False):
            self._draw_pause_overlay(g)

    def _draw_word_card(self, wd, is_target, now):
        de_size = eng.measure_word_card(wd, use_script=self.use_urdu_script, max_card_w=max(240, self.w - 64))
        rect = pygame.Rect(int(wd.x - wd.w / 2), int(wd.y - wd.h / 2), int(wd.w), int(wd.h))

        if wd.err_flash > 0:
            border = theme.RED
            fill = (68, 22, 32, 242)
            glow = (255, 80, 100, 90)
        elif wd.boss:
            border = theme.PINK if is_target else (188, 72, 134)
            fill = (42, 20, 44, 238)
            glow = (255, 118, 188, 70 if is_target else 35)
        elif is_target:
            border = theme.GOLD
            fill = (28, 34, 58, 242)
            glow = (250, 210, 88, 60)
        else:
            border = theme.BORDER_LIGHT
            fill = (22, 26, 44, 225)
            glow = None

        ui.draw_panel(self.screen, rect, fill=fill, border=border, radius=15, border_w=2 if (is_target or wd.boss) else 1, shadow=True, glow=glow)

        if wd.enemy or wd.boss:
            kind = "boss" if wd.boss else {"racer": "dart", "drifter": "ghost", "tank": "tank"}[wd.enemy]
            extras.draw_enemy(self.screen, kind, rect.centerx, rect.y - 24, now)
        if wd.enemy:
            label, col = enemies.TYPES[wd.enemy][:2]
            if wd.enemy == "tank" and not wd.shield:
                label = "TANK  x3 · shield broken"
            pygame.draw.rect(self.screen, col, rect.inflate(6, 6), width=3 if wd.shield else 1, border_radius=18)
            tag = ui.get_font(13, bold=True).render(label, True, col)
            self.screen.blit(tag, tag.get_rect(midbottom=(rect.centerx, rect.y - 40)))
        hidden = wd.listen and not wd.revealed

        # Row 1: seq badge + article badge + German text
        de_font = ui.get_font(de_size, bold=True)
        art_font = ui.get_font(14, bold=True)
        done_n = wd.typed_chars()
        done_str = wd.de[:done_n]
        rest_str = wd.de[done_n:]
        if wd.recall and not wd.revealed:
            rest_shown = "".join("_" if eng.keyof(c) else c for c in rest_str)
        else:
            rest_shown = rest_str

        art_w = (art_font.size(wd.art)[0] + 16) if wd.art else 0
        seq_w = 28
        de_total_w = de_font.size(done_str + rest_shown)[0]
        row1_w = seq_w + 8 + (art_w + 8 if wd.art else 0) + de_total_w
        x = rect.centerx - row1_w // 2
        row1_y = rect.y + 24

        # Sequence badge
        seq_col = theme.PINK if wd.boss else (theme.GOLD if is_target else theme.CYAN)
        srect = pygame.Rect(x, row1_y - 12, 24, 24)
        pygame.draw.rect(self.screen, (seq_col[0] // 5 + 16, seq_col[1] // 5 + 18, seq_col[2] // 5 + 24), srect, border_radius=7)
        pygame.draw.rect(self.screen, seq_col, srect, width=1, border_radius=7)
        ss = ui.get_font(13, bold=True).render(str(wd.seq or 1), True, seq_col)
        self.screen.blit(ss, ss.get_rect(center=srect.center))
        x += seq_w + 8

        # Article pill
        if wd.art:
            acol = theme.CYAN if (hidden or wd.typed < wd.lead) else theme.ARTICLE_COLORS.get(wd.art.lower(), theme.CYAN)
            arect = pygame.Rect(x, row1_y - 11, art_w, 22)
            pygame.draw.rect(self.screen, (acol[0] // 5 + 16, acol[1] // 5 + 18, acol[2] // 5 + 24), arect, border_radius=6)
            pygame.draw.rect(self.screen, acol, arect, width=1, border_radius=6)
            arts = art_font.render("?" if (hidden or wd.typed < wd.lead) else wd.art, True, acol)
            self.screen.blit(arts, arts.get_rect(center=arect.center))
            x += art_w + 8

        # German typed + remaining
        if done_str:
            ds = de_font.render(done_str, True, theme.GREEN)
            self.screen.blit(ds, ds.get_rect(midleft=(x, row1_y)))
            x += ds.get_width()
        if rest_shown:
            todo_col = theme.PINK if wd.boss else (theme.TEXT if is_target else theme.TEXT_DIM)
            rs = de_font.render(rest_shown, True, todo_col)
            self.screen.blit(rs, rs.get_rect(midleft=(x, row1_y)))
            if is_target and int(now * 2.5) % 2 == 0:
                pygame.draw.rect(self.screen, theme.GOLD, (x, row1_y + de_font.get_height() // 2 - 2, max(10, de_font.size(rest_shown[0])[0]), 3), border_radius=1)

        # Row 2: English + pulsing Urdu badge
        meta_font = ui.get_font(15)
        en_s = meta_font.render("Listen... (SPACE)" if hidden else wd.en, True, theme.TEXT_DIM)
        ur = "" if hidden else wd.urdu_text(self.use_urdu_script)
        pulse = 0.5 + 0.5 * math.sin(now * 3.4)
        ur_surf = None
        if ur:
            ur_col = theme.lerp_color(theme.TEXT_DIM, theme.GOLD, 0.35 + 0.65 * pulse)
            if self.use_urdu_script and ui.has_arabic_chars(ur):
                ur_surf = ui.render_urdu_surface(ur, 18, ur_col, nastaliq=False)
            else:
                ur_surf = meta_font.render(ur, True, ur_col)

        row2_y = rect.bottom - (26 if (self.use_urdu_script and ur_surf) else 22)
        gap = 14
        pill_pad = 16
        total_r2 = en_s.get_width() + (gap + ur_surf.get_width() + pill_pad if ur_surf else 0)
        rx = rect.centerx - total_r2 // 2
        self.screen.blit(en_s, en_s.get_rect(midleft=(rx, row2_y)))
        if ur_surf:
            rx += en_s.get_width() + gap
            ph = max(24, ur_surf.get_height() + 6)
            upill = pygame.Rect(rx, row2_y - ph // 2, ur_surf.get_width() + pill_pad, ph)
            p_bg = theme.lerp_color((32, 34, 52), (58, 48, 24), pulse)
            p_bd = theme.lerp_color(theme.BORDER, theme.GOLD, 0.3 + 0.7 * pulse)
            pygame.draw.rect(self.screen, p_bg, upill, border_radius=ph // 2)
            pygame.draw.rect(self.screen, p_bd, upill, width=1, border_radius=ph // 2)
            self.screen.blit(ur_surf, ur_surf.get_rect(center=upill.center))

    def _draw_cannon(self, g):
        cx = int(round(g["cannon_x"])) if g["cannon_x"] is not None else self.w // 2
        cy = self.deck_y
        ang = g["aim_angle"]
        rec = g["recoil"] * 10.0

        # Barrel
        bx0 = cx - math.cos(ang) * rec
        by0 = (cy - 18) - math.sin(ang) * rec
        bx1 = cx + math.cos(ang) * (46 - rec)
        by1 = (cy - 18) + math.sin(ang) * (46 - rec)
        perp_x = -math.sin(ang)
        perp_y = math.cos(ang)
        b_pts = [
            (bx0 + perp_x * 9, by0 + perp_y * 9),
            (bx0 - perp_x * 9, by0 - perp_y * 9),
            (bx1 - perp_x * 6, by1 - perp_y * 6),
            (bx1 + perp_x * 6, by1 + perp_y * 6),
        ]
        pygame.draw.polygon(self.screen, (74, 84, 122), b_pts)
        pygame.draw.polygon(self.screen, theme.CYAN, b_pts, 2)

        # Muzzle flash
        if g["flash"] > 0:
            fl_r = int(28 * (g["flash"] / 0.14))
            fs = pygame.Surface((fl_r * 2 + 6, fl_r * 2 + 6), pygame.SRCALPHA)
            pygame.draw.circle(fs, (250, 210, 88, 220), (fl_r + 3, fl_r + 3), fl_r)
            pygame.draw.circle(fs, (255, 255, 255, 240), (fl_r + 3, fl_r + 3), max(2, fl_r // 2))
            self.screen.blit(fs, (int(bx1) - fl_r - 3, int(by1) - fl_r - 3))

        # Turret base body
        body_rect = pygame.Rect(cx - 38, cy - 22, 76, 26)
        pygame.draw.rect(self.screen, (38, 44, 68), body_rect, border_radius=12)
        pygame.draw.rect(self.screen, theme.BORDER_LIGHT, body_rect, width=2, border_radius=12)
        pygame.draw.circle(self.screen, (28, 34, 54), (cx, cy - 18), 18)
        core_col = theme.PINK if g.get("boss") else theme.GOLD
        pygame.draw.circle(self.screen, core_col, (cx, cy - 18), 18, width=2)
        pygame.draw.circle(self.screen, core_col, (cx, cy - 18), 6)
        # Wheels / energy pods
        for wx in (cx - 26, cx, cx + 26):
            pygame.draw.circle(self.screen, theme.CYAN if wx == cx else (88, 100, 140), (wx, cy + 2), 6)
            pygame.draw.circle(self.screen, (18, 22, 34), (wx, cy + 2), 2)

    def _draw_hud(self, mouse, now):
        g = self.g
        hud_surf = pygame.Surface((self.w, HUD_H), pygame.SRCALPHA)
        hud_surf.fill((16, 18, 32, 224))
        self.screen.blit(hud_surf, (0, 0))
        pygame.draw.line(self.screen, theme.BORDER, (0, HUD_H), (self.w, HUD_H), 1)

        x = 16
        # Back button
        back_b = ui.Button((x, 15, 86, 36), label="Menu", icon="back", tag="menu", font_size=13, radius=10)
        back_b.draw(self.screen, mouse)
        self.hud_buttons.append(back_b)
        x += 98

        # Level name + progress bar
        name = _short_level_title(g["level_meta"]["name"])
        if len(name) > 22:
            name = name[:21] + "…"
        ns = ui.get_font(15, bold=True).render(name, True, theme.TEXT)
        self.screen.blit(ns, (x, 14))
        seen = len(g["level_seen"])
        total = max(1, g["level_total"])
        bar_w = 132
        ui.draw_progress_bar(self.screen, (x, 39, bar_w, 8), seen / total, fill=theme.GREEN, radius=4)
        ps = ui.get_mono(11, bold=True).render(f"{seen}/{total}", True, theme.GREEN)
        self.screen.blit(ps, (x + bar_w + 8, 36))
        x += max(ns.get_width(), bar_w + 54) + 22

        # Stat pills
        stats = [
            ("SCORE", str(g["score"]), theme.GOLD),
            ("OK", str(g["killed"]), theme.GREEN),
            ("MISS", str(g["missed"]), theme.RED if g["missed"] else theme.TEXT_DIM),
            ("COMBO", f"{g['combo']}×" if g["combo"] >= 3 else str(g["combo"]), theme.PINK if g["combo"] >= 5 else theme.CYAN),
        ]
        for label, val, col in stats:
            if x > self.w - 390:
                break
            ls = ui.get_font(10, bold=True).render(label, True, theme.TEXT_MUTED)
            vs = ui.get_mono(16, bold=True).render(val, True, col)
            pw = max(62, max(ls.get_width(), vs.get_width()) + 22)
            pr = pygame.Rect(x, 12, pw, 42)
            pygame.draw.rect(self.screen, (26, 30, 48), pr, border_radius=10)
            pygame.draw.rect(self.screen, (52, 58, 86), pr, width=1, border_radius=10)
            self.screen.blit(ls, ls.get_rect(midtop=(pr.centerx, pr.y + 5)))
            self.screen.blit(vs, vs.get_rect(midbottom=(pr.centerx, pr.bottom - 4)))
            x += pw + 8

        # Right-side controls
        rx = self.w - 16
        for label, icon, tag, bw, act, col in [
            ("?", None, "help", 38, g["help"], theme.GOLD),
            ("Play" if g.get("paused", False) else "Pause", None, "pause", 62, g.get("paused", False), theme.CYAN),
            ("اردو" if self.use_urdu_script else "UR", None, "script", 54, self.use_urdu_script, theme.GOLD),
            ("SFX", "bolt", "sfx", 64, self.sfx.enabled, theme.GREEN),
            ("", "sound_on" if self.speaker.enabled else "sound_off", "voice", 38, self.speaker.enabled, theme.CYAN),
        ]:
            rx -= bw
            btn = ui.Button(
                (rx, 15, bw, 36),
                label=label,
                icon=icon,
                tag=tag,
                active=act,
                active_bg=(col[0] // 4 + 18, col[1] // 4 + 20, col[2] // 4 + 28),
                active_border=col,
                font_size=13,
                radius=10,
            )
            btn.draw(self.screen, mouse)
            self.hud_buttons.append(btn)
            rx -= 10

        # Speed control
        rx -= 30
        sp_up = ui.Button((rx, 15, 30, 36), label="+", tag="spd_up", font_size=16, radius=8)
        sp_up.draw(self.screen, mouse)
        self.hud_buttons.append(sp_up)
        rx -= 52
        sp_txt = ui.get_mono(13, bold=True).render(f"{g['speed']:.2f}×", True, theme.TEXT)
        self.screen.blit(sp_txt, sp_txt.get_rect(center=(rx + 26, 33)))
        rx -= 32
        sp_dn = ui.Button((rx, 15, 30, 36), label="-", tag="spd_down", font_size=16, radius=8)
        sp_dn.draw(self.screen, mouse)
        self.hud_buttons.append(sp_dn)

    def _draw_footer(self, g):
        fy = self.h - FOOTER_H
        fs = pygame.Surface((self.w, FOOTER_H), pygame.SRCALPHA)
        fs.fill((12, 14, 24, 238))
        self.screen.blit(fs, (0, fy))
        pygame.draw.line(self.screen, theme.BORDER, (0, fy), (self.w, fy), 1)

        if g["section"] == "words" and not g.get("boss"):
            bcount = len(g.get("batch", []))
            cyc = len(g.get("typed_words_in_cycle", set()))
            btotal = max(1, g.get("level_total", 1))
            btxt = f"Batch {bcount}/{eng.BOSS_EVERY}  •  Cycle {cyc}/{btotal}"
            bs = ui.get_font(12, bold=True).render(btxt, True, theme.PINK)
            self.screen.blit(bs, (18, fy + 14))
            bx = 18 + bs.get_width() + 12
            for i in range(eng.BOSS_EVERY):
                pygame.draw.circle(self.screen, theme.PINK if i < bcount else (54, 48, 72), (bx + i * 14, fy + 22), 4)
        elif g.get("boss"):
            bs = ui.get_font(12, bold=True).render("Recall round active — type the German from memory!", True, theme.PINK)
            self.screen.blit(bs, (18, fy + 14))
        else:
            bs = ui.get_font(12, bold=True).render("Press ? for Merkhilfe sound-alikes & story", True, theme.GOLD)
            self.screen.blit(bs, (18, fy + 14))

        hints = ui.get_font(12).render("ESC Menu  •  TAB Reset word  •  ? Help  •  +/- Speed  •  F2 Voice  •  F3 SFX", True, theme.TEXT_MUTED)
        self.screen.blit(hints, hints.get_rect(midright=(self.w - 18, fy + FOOTER_H // 2)))

    def _draw_pause_overlay(self, g):
        dim = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
        dim.fill((6, 8, 16, 178))
        self.screen.blit(dim, (0, 0))

        mw, mh = 360, 180
        mrect = pygame.Rect((self.w - mw) // 2, (self.h - mh) // 2, mw, mh)
        ui.draw_panel(self.screen, mrect, fill=(22, 26, 44, 248), border=theme.CYAN, radius=18, border_w=2, shadow=True, glow=(72, 212, 245, 55))

        title = ui.get_font(28, bold=True).render("PAUSED", True, theme.TEXT)
        self.screen.blit(title, title.get_rect(center=(mrect.centerx, mrect.y + 58)))

        hint = ui.get_font(14).render("Click anywhere or press Space / Esc to resume", True, theme.TEXT_DIM)
        self.screen.blit(hint, hint.get_rect(center=(mrect.centerx, mrect.y + 108)))

        hint2 = ui.get_font(12).render("F1 / Pause toggles pause while playing", True, theme.TEXT_MUTED)
        self.screen.blit(hint2, hint2.get_rect(center=(mrect.centerx, mrect.y + 138)))

    def _draw_help_overlay(self, g):
        dim = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
        dim.fill((6, 8, 16, 178))
        self.screen.blit(dim, (0, 0))

        tgt = eng.sequence_word(g)
        if tgt is None:
            return
        mn = eng.MNEMONICS.get(eng.keyof(tgt.de))
        mw = min(self.w - 80, 790)
        mh = 568 if mn else 330
        mrect = pygame.Rect((self.w - mw) // 2, (self.h - mh) // 2, mw, mh)
        ui.draw_panel(self.screen, mrect, fill=(22, 26, 44, 250), border=theme.GOLD, radius=18, border_w=2, shadow=True, glow=(250, 210, 88, 55))

        x = mrect.x + 28
        y = mrect.y + 22
        badge = ui.get_font(12, bold=True).render("MERKHILFE  MEMORY CARD", True, theme.GOLD)
        self.screen.blit(badge, (x, y))
        y += 26

        if mn is not None:
            de_s = ui.get_font(26, bold=True).render(mn[0], True, theme.TEXT)
            self.screen.blit(de_s, (x, y))
            y += 38
            resp = mnemonics.urdu_sound(mn[0])
            if resp:
                rs = ui.render_urdu_surface(resp, 24, theme.CYAN, nastaliq=True)
                self.screen.blit(rs, (x, y))
                y += rs.get_height() + 10
            self.screen.blit(ui.get_font(16).render(f"=  {mn[1]}", True, theme.GREEN), (x, y))
            y += 24
            self.screen.blit(ui.get_font(15).render(f"=  {mn[2]}", True, theme.TEXT_DIM), (x, y))
            y += 32

            # Word-by-word sound-alikes
            for de, en, ur, sounds in mn[3]:
                row_r = pygame.Rect(x, y, mw - 56, 30)
                pygame.draw.rect(self.screen, (30, 36, 58), row_r, border_radius=8)
                self.screen.blit(ui.get_font(14, bold=True).render(de, True, theme.TEXT), (row_r.x + 12, row_r.y + 6))
                self.screen.blit(ui.get_font(13).render(f"= {en}  ({ur})", True, theme.TEXT_DIM), (row_r.x + 120, row_r.y + 7))
                snd_s = ui.get_font(13, bold=True).render("~ " + " / ".join(sounds), True, theme.GOLD)
                self.screen.blit(snd_s, snd_s.get_rect(midright=(row_r.right - 12, row_r.centery)))
                y += 36

            y += 12
            ui.draw_marked_text(self.screen, x, y, mn[4], ui.get_font(15), base_color=theme.TEXT, hi_color=theme.GOLD, max_width=mw - 56)
        else:
            full_de = f"{tgt.art} {tgt.de}".strip()
            self.screen.blit(ui.get_font(28, bold=True).render(full_de, True, theme.TEXT), (x, y))
            y += 44
            resp = mnemonics.urdu_sound(tgt.de)
            if resp:
                rs = ui.render_urdu_surface(resp, 28, theme.GOLD, nastaliq=True)
                self.screen.blit(rs, (x, y))
                y += rs.get_height() + 10
            self.screen.blit(ui.get_font(18).render(f"=  {tgt.en}", True, theme.GREEN), (x, y))
            y += 30
            ur = tgt.urdu_text(self.use_urdu_script)
            if ur:
                if self.use_urdu_script and ui.has_arabic_chars(ur):
                    us = ui.render_urdu_surface(ur, 22, theme.CYAN, nastaliq=True)
                    self.screen.blit(us, (x, y))
                else:
                    self.screen.blit(ui.get_font(16).render(f"=  {ur}", True, theme.CYAN), (x, y))
            y += 44
            self.screen.blit(ui.get_font(13).render("Approximate Urdu pronunciation respelling — read aloud to memorize!", True, theme.TEXT_MUTED), (x, y))

        hint = ui.get_font(13, bold=True).render("Click or press any key to resume", True, theme.TEXT_DIM)
        self.screen.blit(hint, hint.get_rect(midbottom=(mrect.centerx, mrect.bottom - 18)))

    # ------------------------------------------------------------ TRAINER events
    def _handle_trainer_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for btn in self.trainer_buttons:
                if btn.hit(event.pos):
                    self._trigger_trainer_button(btn.tag)
                    return
        elif event.type == pygame.KEYDOWN:
            k = event.key
            if k == pygame.K_ESCAPE:
                self.state = "menu"
                self.sfx.play("ui_click")
                return
            if self.trainer_mode == "learn":
                if k in (pygame.K_RIGHT, pygame.K_RETURN, pygame.K_KP_ENTER):
                    self._trainer_step(1)
                elif k == pygame.K_LEFT:
                    self._trainer_step(-1)
                elif k == pygame.K_SPACE:
                    self._trainer_speak()
            else:
                if k in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    self._submit_quiz()
                elif k == pygame.K_BACKSPACE:
                    self.quiz_input = self.quiz_input[:-1]
                elif event.unicode == "?":
                    self.quiz_peek = True
                    self.sfx.play("ui_click")
                elif event.unicode and event.unicode.isprintable() and self.quiz_feedback is None:
                    self.quiz_input += event.unicode

    def _trainer_items(self):
        return mnemonics.SENTENCES if self.trainer_scope == "sentences" else self.trainer_words

    def _trainer_step(self, delta):
        items = self._trainer_items()
        if not items:
            return
        self.trainer_idx = (self.trainer_idx + delta) % len(items)
        self.sfx.play("ui_move")
        self._trainer_speak()

    def _trainer_speak(self):
        items = self._trainer_items()
        if not items:
            return
        de = items[self.trainer_idx][0]
        if self.trainer_scope == "words":
            de = re.sub(r"^(der|die|das)\s+", "", de)
        self.speaker.speak(de)

    def _trigger_trainer_button(self, tag):
        if tag == "back":
            self.state = "menu"
            self.sfx.play("ui_click")
        elif tag == "mode_learn":
            self.open_trainer("learn", self.trainer_scope)
        elif tag == "mode_quiz":
            self.open_trainer("quiz", self.trainer_scope)
        elif tag == "scope_sent":
            self.open_trainer(self.trainer_mode, "sentences")
        elif tag == "scope_word":
            self.open_trainer(self.trainer_mode, "words")
        elif tag == "prev":
            self._trainer_step(-1)
        elif tag == "next":
            self._trainer_step(1)
        elif tag == "speak":
            self._trainer_speak()
        elif tag == "peek":
            self.quiz_peek = True
            self.sfx.play("ui_click")
        elif tag == "submit":
            self._submit_quiz()
        elif tag == "next_quiz":
            self._next_quiz_item()

    # ------------------------------------------------------------ TRAINER draw
    def _draw_trainer(self, mouse):
        self.trainer_buttons = []
        pad_x = max(32, int(self.w * 0.05))

        # Top toolbar
        back_b = ui.Button((pad_x, 22, 92, 38), label="Menu", icon="back", tag="back", radius=12)
        back_b.draw(self.screen, mouse)
        self.trainer_buttons.append(back_b)

        title = ui.get_font(22, bold=True).render("MERKHILFE TRAINER", True, theme.GOLD)
        self.screen.blit(title, (pad_x + 112, 26))

        rx = self.w - pad_x
        for label, tag, bw, act, col in [
            ("Words", "scope_word", 92, self.trainer_scope == "words", theme.CYAN),
            ("Sentences", "scope_sent", 112, self.trainer_scope == "sentences", theme.CYAN),
            ("Quiz", "mode_quiz", 82, self.trainer_mode == "quiz", theme.PINK),
            ("Learn", "mode_learn", 86, self.trainer_mode == "learn", theme.GREEN),
        ]:
            rx -= bw
            btn = ui.Button(
                (rx, 22, bw, 38),
                label=label,
                tag=tag,
                active=act,
                active_bg=(col[0] // 4 + 18, col[1] // 4 + 20, col[2] // 4 + 28),
                active_border=col,
                font_size=13,
                radius=19,
            )
            btn.draw(self.screen, mouse)
            self.trainer_buttons.append(btn)
            rx -= 8

        # Main centered card
        cw = min(self.w - pad_x * 2, 860)
        ch = min(self.h - 160, 548)
        crect = pygame.Rect((self.w - cw) // 2, 90, cw, ch)
        ui.draw_panel(self.screen, crect, fill=(22, 26, 44, 240), border=theme.BORDER_LIGHT, radius=18, border_w=1, shadow=True)

        if self.trainer_mode == "learn":
            self._draw_trainer_learn(crect, mouse)
        else:
            self._draw_trainer_quiz(crect, mouse)

    def _draw_trainer_learn(self, crect, mouse):
        items = self._trainer_items()
        if not items:
            s = ui.get_font(18).render("No items found.", True, theme.TEXT_DIM)
            self.screen.blit(s, s.get_rect(center=crect.center))
            return
        self.trainer_idx %= len(items)
        item = items[self.trainer_idx]
        x, y = crect.x + 32, crect.y + 24

        prog = ui.get_mono(13, bold=True).render(f"{self.trainer_idx + 1} / {len(items)}", True, theme.TEXT_DIM)
        self.screen.blit(prog, (x, y))
        spk = ui.Button((crect.right - 134, crect.y + 18, 106, 34), label="Speak", icon="sound_on", tag="speak", radius=17)
        spk.draw(self.screen, mouse)
        self.trainer_buttons.append(spk)
        y += 38

        if self.trainer_scope == "sentences":
            de, en, ur_rom, parts, story = item
            self.screen.blit(ui.get_font(26, bold=True).render(de, True, theme.TEXT), (x, y))
            y += 40
            resp = mnemonics.urdu_sound(de)
            if resp:
                rs = ui.render_urdu_surface(resp, 24, theme.CYAN, nastaliq=True)
                self.screen.blit(rs, (x, y))
                y += rs.get_height() + 8
            self.screen.blit(ui.get_font(16, bold=True).render(f"=  {en}", True, theme.GREEN), (x, y))
            y += 24
            self.screen.blit(ui.get_font(15).render(f"=  {ur_rom}", True, theme.TEXT_DIM), (x, y))
            y += 34

            for w_de, w_en, w_ur, sounds in parts:
                rr = pygame.Rect(x, y, crect.w - 64, 30)
                pygame.draw.rect(self.screen, (30, 36, 58), rr, border_radius=8)
                self.screen.blit(ui.get_font(14, bold=True).render(w_de, True, theme.TEXT), (rr.x + 12, rr.y + 6))
                self.screen.blit(ui.get_font(13).render(f"= {w_en}  ({w_ur})", True, theme.TEXT_DIM), (rr.x + 124, rr.y + 7))
                snd_s = ui.get_font(13, bold=True).render("~ " + " / ".join(sounds), True, theme.GOLD)
                self.screen.blit(snd_s, snd_s.get_rect(midright=(rr.right - 12, rr.centery)))
                y += 35

            y += 10
            ui.draw_marked_text(self.screen, x, y, story, ui.get_font(15), base_color=theme.TEXT, hi_color=theme.GOLD, max_width=crect.w - 64)
        else:
            de, en, ur_scr, ur_rom = item
            self.screen.blit(ui.get_font(40, bold=True).render(de, True, theme.TEXT), (x, y + 20))
            bare = re.sub(r"^(der|die|das)\s+", "", de)
            resp = mnemonics.urdu_sound(bare)
            ry = y + 86
            if resp:
                rs = ui.render_urdu_surface(resp, 34, theme.GOLD, nastaliq=True)
                self.screen.blit(rs, (x, ry))
                ry += rs.get_height() + 18
            self.screen.blit(ui.get_font(22, bold=True).render(f"=  {en}", True, theme.GREEN), (x, ry))
            ry += 38
            if ur_scr:
                us = ui.render_urdu_surface(ur_scr, 28, theme.CYAN, nastaliq=True)
                self.screen.blit(us, (x, ry))
            elif ur_rom:
                self.screen.blit(ui.get_font(20).render(f"=  {ur_rom}", True, theme.CYAN), (x, ry))
            note = ui.get_font(13).render("Rule-based Urdu respelling — press SPACE to hear German pronunciation.", True, theme.TEXT_MUTED)
            self.screen.blit(note, (x, crect.bottom - 56))

        # Bottom Prev/Next navigation
        nav_y = crect.bottom + 18
        prev_b = ui.Button((crect.centerx - 150, nav_y, 130, 40), label="Prev", icon="left", tag="prev", radius=20)
        next_b = ui.Button((crect.centerx + 20, nav_y, 130, 40), label="Next", icon="right", tag="next",
                           bg=(40, 140, 92), hover_bg=(56, 170, 110), border=theme.GREEN, fg=(10, 22, 16), radius=20)
        prev_b.draw(self.screen, mouse)
        next_b.draw(self.screen, mouse)
        self.trainer_buttons.extend([prev_b, next_b])

    def _draw_trainer_quiz(self, crect, mouse):
        if self.quiz_current is None:
            return
        x, y = crect.x + 32, crect.y + 24
        known_count = len(self.trainer_known_sent if self.trainer_scope == "sentences" else self.trainer_known_word)
        total_count = len(self._trainer_items())
        prog = ui.get_mono(13, bold=True).render(f"Known {known_count}/{total_count}  •  {len(self.quiz_queue) + 1} left in round", True, theme.TEXT_DIM)
        self.screen.blit(prog, (x, y))
        y += 40

        if self.trainer_scope == "sentences":
            de, en, ur_rom, parts, story = self.quiz_current
            self.screen.blit(ui.get_font(22, bold=True).render(en, True, theme.GREEN), (x, y))
            y += 34
            self.screen.blit(ui.get_font(17).render(ur_rom, True, theme.TEXT_DIM), (x, y))
            y += 38
            y = ui.draw_marked_text(self.screen, x, y, story, ui.get_font(16), base_color=theme.TEXT, hi_color=theme.GOLD, max_width=crect.w - 64)
            y += 14
            if self.quiz_peek:
                for _, w_en, _, sounds in parts:
                    self.screen.blit(ui.get_font(13, bold=True).render(f"{w_en:<20} ~ {' / '.join(sounds)}", True, theme.GOLD), (x + 8, y))
                    y += 22
        else:
            de, en, ur_scr, ur_rom = self.quiz_current
            self.screen.blit(ui.get_font(11, bold=True).render("ENGLISH MEANING", True, theme.TEXT_MUTED), (x, y))
            y += 18
            self.screen.blit(ui.get_font(30, bold=True).render(en, True, theme.GREEN), (x, y))
            y += 48
            if ur_scr:
                self.screen.blit(ui.get_font(11, bold=True).render("URDU MEANING", True, theme.TEXT_MUTED), (x, y))
                y += 16
                us = ui.render_urdu_surface(ur_scr, 30, theme.CYAN, nastaliq=True)
                self.screen.blit(us, (x, y))
                y += us.get_height() + 18
            elif ur_rom:
                self.screen.blit(ui.get_font(11, bold=True).render("URDU MEANING", True, theme.TEXT_MUTED), (x, y))
                y += 18
                self.screen.blit(ui.get_font(20).render(ur_rom, True, theme.CYAN), (x, y))
                y += 38
            if self.quiz_peek:
                bare = re.sub(r"^(der|die|das)\s+", "", de)
                resp = mnemonics.urdu_sound(bare)
                if resp:
                    self.screen.blit(ui.get_font(11, bold=True).render("GERMAN SOUND (URDU RESPELLING)", True, theme.GOLD), (x, y))
                    y += 16
                    rs = ui.render_urdu_surface(resp, 28, theme.GOLD, nastaliq=True)
                    self.screen.blit(rs, (x, y))

        # Input box
        in_rect = pygame.Rect(x, crect.bottom - 138, crect.w - 64, 52)
        ui.draw_panel(self.screen, in_rect, fill=(14, 18, 30, 250), border=theme.GOLD if self.quiz_feedback is None else (theme.GREEN if self.quiz_feedback[0] == "ok" else theme.RED), radius=12, border_w=2, shadow=False)
        shown = self.quiz_input or "Type the German here..."
        tcol = theme.TEXT if self.quiz_input else theme.TEXT_MUTED
        ts = ui.get_font(20, bold=bool(self.quiz_input)).render(shown, True, tcol)
        self.screen.blit(ts, ts.get_rect(midleft=(in_rect.x + 18, in_rect.centery)))
        if self.quiz_feedback is None and int(time.time() * 2.2) % 2 == 0:
            caret_x = in_rect.x + 18 + (ts.get_width() + 3 if self.quiz_input else 0)
            pygame.draw.line(self.screen, theme.GOLD, (caret_x, in_rect.y + 14), (caret_x, in_rect.bottom - 14), 2)

        # Feedback line
        if self.quiz_feedback:
            kind, msg, ans_de = self.quiz_feedback
            col = theme.GREEN if kind == "ok" else theme.RED
            fs = ui.get_font(16, bold=True).render(f"{msg}   {ans_de}", True, col)
            self.screen.blit(fs, (x, crect.bottom - 68))

        # Action buttons
        btn_y = crect.bottom + 18
        peek_b = ui.Button((crect.centerx - 190, btn_y, 128, 40), label="Peek ?", tag="peek", radius=20)
        peek_b.draw(self.screen, mouse)
        self.trainer_buttons.append(peek_b)
        if self.quiz_feedback is None:
            sub_b = ui.Button((crect.centerx - 42, btn_y, 180, 40), label="Check  (Enter)", tag="submit",
                              bg=(40, 140, 92), hover_bg=(56, 170, 110), border=theme.GREEN, fg=(10, 22, 16), radius=20)
        else:
            sub_b = ui.Button((crect.centerx - 42, btn_y, 180, 40), label="Next  (Enter)", tag="next_quiz",
                              bg=(68, 86, 146), hover_bg=(86, 108, 176), border=theme.CYAN, radius=20)
        sub_b.draw(self.screen, mouse)
        self.trainer_buttons.append(sub_b)


def main():
    use_script = "--urdu-script" in sys.argv
    app = WortfallApp(use_urdu_script=use_script)
    app.run()


if __name__ == "__main__":
    main()
