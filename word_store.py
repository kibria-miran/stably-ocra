"""Fast, single-pass cached loader and indexer for words.json (109k+ entries).

Replaces repeated json.load() calls across levels.py, merkhilfe.py, and
wortfall_gui.py.  Caches a compact pickle index under ~/.wortfall/ keyed by
words.json size and mtime so subsequent startups are near-instant.
"""
import json
import os
import pickle
import random
from pathlib import Path

import config
from words import WORDS as _BASE_WORDS

_ROMAN = {w[1].lower(): w[4] for w in _BASE_WORDS}
_WORDS_PATH = Path(__file__).resolve().parent / "words.json"
_CACHE_PATH = config.APP_DIR / "words_index.pkl"

CEFR_ORDER = ("cefr_A1", "cefr_A2", "cefr_B1", "cefr_B2", "cefr_C1", "cefr_C2")
CEFR_LABELS = {
    "cefr_A1": "A1 Beginner",
    "cefr_A2": "A2 Elementary",
    "cefr_B1": "B1 Intermediate",
    "cefr_B2": "B2 Upper-Int",
    "cefr_C1": "C1 Advanced",
    "cefr_C2": "C2 Mastery",
}

_STATE = None


def split_article(de):
    """Split 'der Hund' -> ('der', 'Hund'); otherwise ('', de)."""
    de = str(de or "").strip()
    parts = de.split(" ", 1)
    if len(parts) == 2 and parts[0] in ("der", "die", "das"):
        return parts[0], parts[1].strip()
    return "", de


def bare_key(de):
    _, word = split_article(de)
    return word.lower()


def to_tuple(entry):
    """Convert a JSON word dict to (article, german, english, urdu_script, urdu_roman)."""
    if isinstance(entry, tuple) and len(entry) == 5:
        return entry
    de_raw = str(entry.get("de", "")).strip()
    en = str(entry.get("en", "")).strip()
    art, de = split_article(de_raw)
    ur = str(entry.get("ur") or "")
    ur_roman = str(entry.get("ur_roman") or _ROMAN.get(de.lower(), ur))
    return (art, de, en, ur, ur_roman)


def _build_index(path):
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    if not isinstance(raw, list):
        raw = []

    entries = []
    by_cat = {}
    by_pos = {}
    for e in raw:
        if not isinstance(e, dict):
            continue
        de = str(e.get("de", "")).strip()
        en = str(e.get("en", "")).strip()
        if not de or not en or not any(c.isalnum() for c in de):
            continue
        idx = len(entries)
        entries.append(to_tuple(e))
        cat = str(e.get("category") or "misc")
        pos = str(e.get("pos") or "other")
        by_cat.setdefault(cat, []).append(idx)
        by_pos.setdefault(pos, []).append(idx)

    return {
        "count": len(entries),
        "entries": entries,
        "by_cat": by_cat,
        "by_pos": by_pos,
    }


def _stat_sig(path):
    try:
        st = os.stat(path)
        return (st.st_size, int(st.st_mtime))
    except OSError:
        return (0, 0)


def _ensure_loaded(path=None):
    global _STATE
    if _STATE is not None and path is None:
        return _STATE

    target = Path(path) if path else _WORDS_PATH
    sig = _stat_sig(target)

    # Try fast binary cache first
    if path is None and _CACHE_PATH.exists():
        try:
            with open(_CACHE_PATH, "rb") as f:
                cached = pickle.load(f)
            if cached.get("sig") == sig and "entries" in cached:
                _STATE = cached
                return _STATE
        except (OSError, pickle.UnpicklingError, ValueError, KeyError, AttributeError):
            pass

    try:
        data = _build_index(target)
    except (OSError, ValueError):
        data = {"count": 0, "entries": [], "by_cat": {}, "by_pos": {}}
    data["sig"] = sig

    if path is None and data["count"] > 0:
        try:
            config.APP_DIR.mkdir(parents=True, exist_ok=True)
            tmp = _CACHE_PATH.with_name("words_index.pkl.tmp")
            with open(tmp, "wb") as f:
                pickle.dump(data, f, protocol=pickle.HIGHEST_PROTOCOL)
            os.replace(tmp, _CACHE_PATH)
        except OSError:
            pass

    if path is None:
        _STATE = data
    return data


def total_count():
    return _ensure_loaded()["count"]


def all_entries():
    """Return list of all (art, de, en, ur, ur_roman) tuples."""
    return _ensure_loaded()["entries"]


def categories(min_count=1):
    """Return [(category, count), ...] sorted by descending count."""
    by_cat = _ensure_loaded()["by_cat"]
    items = [(c, len(idxs)) for c, idxs in by_cat.items() if len(idxs) >= min_count]
    items.sort(key=lambda kv: (-kv[1], kv[0]))
    return items


def parts_of_speech():
    """Return [(pos, count), ...] sorted by descending count."""
    by_pos = _ensure_loaded()["by_pos"]
    items = [(p, len(idxs)) for p, idxs in by_pos.items()]
    items.sort(key=lambda kv: (-kv[1], kv[0]))
    return items


def words_for_category(cat, limit=None, offset=0):
    state = _ensure_loaded()
    idxs = state["by_cat"].get(cat, [])
    if offset:
        idxs = idxs[offset:]
    if limit is not None:
        idxs = idxs[:limit]
    entries = state["entries"]
    return [entries[i] for i in idxs]


def words_for_categories(cats, limit=60, taken=None):
    """Collect up to `limit` unique words across the given categories."""
    state = _ensure_loaded()
    entries = state["entries"]
    by_cat = state["by_cat"]
    seen = taken if taken is not None else set()
    out = []
    for cat in cats:
        for i in by_cat.get(cat, ()):
            t = entries[i]
            key = t[1].lower()
            if key in seen:
                continue
            seen.add(key)
            out.append(t)
            if len(out) >= limit:
                return out
    return out


def sample_words(cat=None, pos=None, n=60, seed=None):
    """Return up to `n` sampled word tuples, optionally filtered by category or pos."""
    state = _ensure_loaded()
    entries = state["entries"]
    if cat is not None and pos is not None:
        pos_set = set(state["by_pos"].get(pos, ()))
        idxs = [i for i in state["by_cat"].get(cat, ()) if i in pos_set]
    elif cat is not None:
        idxs = state["by_cat"].get(cat, ())
    elif pos is not None:
        idxs = state["by_pos"].get(pos, ())
    else:
        idxs = range(len(entries))

    if not idxs:
        return []
    rng = random.Random(seed) if seed is not None else random
    if len(idxs) <= n:
        return [entries[i] for i in idxs]
    chosen = rng.sample(list(idxs), n)
    return [entries[i] for i in chosen]


def trainer_words(limit=3000):
    """Return [(de_with_art, en, ur, ur_roman), ...] for the Merkhilfe trainer.

    Caps the list so browsing/searching stays snappy on 109k+ word files.
    """
    entries = all_entries()
    out = []
    seen = set()
    for art, de, en, ur, ur_roman in entries:
        full_de = f"{art} {de}".strip() if art else de
        if full_de in seen:
            continue
        seen.add(full_de)
        out.append((full_de, en, ur, ur_roman))
        if limit is not None and len(out) >= limit:
            break
    return out
