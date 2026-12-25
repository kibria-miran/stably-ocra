# WORTFALL

Terminal typing game to learn German, with English and Urdu support
(`German = English = Urdu`). Pure Python 3 standard library — no pip dependencies.

## Run

```bash
python3 wortfall_gui.py                 # Pygame GUI (recommended)
python3 wortfall_gui.py --urdu-script   # Pygame GUI with Urdu script glosses
python3 wortfall.py                     # original terminal game (curses)
python3 wortfall.py --urdu-script       # terminal game with Urdu script glosses
```

The Pygame GUI (`wortfall_gui.py`) requires `pygame` (and uses `Pillow` with
`libraqm` if installed for authentic right-to-left Urdu script shaping). The
terminal version uses only Python 3 standard library. Use a terminal at least
80×24 for the curses version. A `.desktop` launcher is included.

## The loop: Merkhilfe + Sentences

1. **Merkhilfe trainer** — from the menu (or `python3 merkhilfe.py [learn|quiz]`):
   20 core A1 sentences, each broken down word by word into sound-alike rhymes you
   already know (English / Roman Urdu), then a silly story stringing the rhymes
   together:

   ```
   Ich trinke gern morgens einen Kaffee
   Ich   = I        = main      ~ itchy / ikh
   trinke = drink   = peeta hoon ~ twinkle / tri-nike
   gern  = gladly   = khushi se ~ germ
   ...
   *ITCHY* me (I) drinks *TWINKLE-NIKE* juice (drink); a *GERM* (like to) with
   *MORE GUNS* (morning) hands me *EYE-NEN* (a) *CALF-AY* (coffee).
   ```

   **learn** walks through sentences (ENTER next, `b` back, `q` quit);
   **quiz** shows the meaning + story and makes you type the German
   (`?` = sound-alike peek); known sentences are tracked in
   `~/.wortfall/mnemonics.json`.

2. **Sentences mode** — menu → *Sentences* (or press `s`): sentences fall and you
   type them character by character, in sequence-number order, no Enter. The pool
   contains 257 sentences: the 20 Merkhilfe sentences plus 237 practice
   phrases from `sentences.py`, split across four sentence levels.

3. **In-game hooks** — while playing Sentences:
   - `?` opens the Merkhilfe card for the current sentence (sound-alikes + story),
     pausing the game until any key.
   - After you shoot a sentence down, a reminder line with its sound-alikes
     (`trinke ~ twinkle · morgens ~ more guns ...`) stays on screen for 6 s.

## Playing

- Type the **numbered** word 1, 2, 3 ... (lowest word first). No Enter needed —
  the cannon fires when the word is complete; typed letters light up green.
- Umlauts: type `a/o/u` for `ä/ö/ü`, `ss` for `ß` (spaces/punctuation ignored).
- `TAB` resets the current word, `ESC` back to the menu (game auto-saves,
  autosaves every 30 s, resumes via *Continue*).
- Menu: ↑↓ section, ←→ level (pages automatically when a section is long),
  ENTER play, Q quit.
- `+`/`-` adjust speed in game, `F2`/`/` toggles sound.

## Vocabulary

`words.json` holds ~2,480 A1+ words in categories (nouns, verbs, food, family,
health, abstract, ...), spread across 44 word levels; `words.py` is the 72-word
starter list used as fallback. Nouns carry their der/die/das article. The menu
wraps its level boxes and pages left/right when there are too many for one
80×24 screen.

## Files

| file | role |
|---|---|
| `wortfall_gui.py` | Pygame GUI (menu, arcade gameplay, Merkhilfe trainer & overlay) |
| `game_engine.py` | pixel-space game state, batch/recall loop, and physics |
| `theme.py` / `ui_widgets.py` | palette, animated sky/weather, widgets & RTL Urdu rendering |
| `sfx.py` | procedural arcade sound effects (no external assets) |
| `wortfall.py` | original terminal game (menu, falling words, cannon, sentences, save) |
| `merkhilfe.py` | memory trainer (learn / quiz), standalone or from the menu |
| `mnemonics.py` | the 20 sentences with per-word sound-alikes and stories |
| `sentences.py` | 237 simple practice sentences |
| `words.json` / `words.py` | vocabulary |
| `tools/gen_content.py` | idempotent vocabulary/sentence generator |
| `tools/audit_content.py` | reports word/sentence counts and level coverage |
| `audio.py` / `config.py` | native sound playback and settings |
| `wortfall.desktop` | desktop launcher |

## Review

Mistyped, missed or revealed words are saved in `~/.wortfall/weak.json`. Press `R` in the menu to practise them; a clean recall lowers their score. Leaving a level shows a session report.

## v2 additions

Menu: `G` cycles learning mode (Classic, Articles, Reverse, Listening), `T` cycles sky theme. Five new levels sit at the end of the Words list (press Left on level 1 to wrap). Enemy types: drone, dart (fast, x2), tank (armoured, type twice, x3), ghost (zigzag, x2).

## Merged build

Combines v2 (review `R`, session report, modes `G`, themes `T`, 5 word levels, enemy sprites) with the updated build (4 sentence modules, unlocking racer/drifter/tank enemies with shields).
