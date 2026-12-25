"""Persistent weak-word tracking (lightweight spaced repetition) and session stats."""
import json
import os

import config

MAX_SCORE = 10
REVIEW_SIZE = 15


def _path():
    return config.APP_DIR / "weak.json"


def _load():
    try:
        with open(_path(), encoding="utf-8") as f:
            data = json.load(f)
        return {k: v for k, v in data.items()
                if len(v["entry"]) == 5 and v["score"] > 0}
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return {}


WEAK = _load()


def save():
    try:
        config.APP_DIR.mkdir(parents=True, exist_ok=True)
        tmp = _path().with_name("weak.json.tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(WEAK, f, ensure_ascii=False)
        os.replace(tmp, _path())
    except OSError:
        pass


def bump(g, wd, delta):
    """Raise (mistake) or lower (success) a word's weakness. Words mode only."""
    if g["section"] != "words":
        return
    item = WEAK.get(wd.de)
    if item is None:
        if delta <= 0:
            return
        item = WEAK[wd.de] = {"score": 0, "entry": list(wd.as_entry())}
    item["score"] = min(MAX_SCORE, item["score"] + delta)
    if delta > 0:
        g["session_weak"].add(wd.de)
    if item["score"] <= 0:
        del WEAK[wd.de]


def weakest(n=REVIEW_SIZE):
    ranked = sorted(WEAK.values(), key=lambda v: -v["score"])
    return [tuple(v["entry"]) for v in ranked[:n]]


def review_meta():
    items = weakest()
    if not items:
        return None
    return {"name": "Weak Word Review", "description": "Your most-missed words",
            "items": items, "fall_speed_mult": 0.8, "spawn_interval": 2.0, "max_words": 1}


def summary(g):
    total = g["keys_ok"] + g["keys_bad"]
    minutes = g["active_t"] / 60.0
    words = [WEAK[d]["entry"] for d in g["session_weak"] if d in WEAK]
    words.sort(key=lambda e: -WEAK[e[1]]["score"])
    return {
        "accuracy": round(100 * g["keys_ok"] / total) if total else 0,
        "wpm": round(g["keys_ok"] / 5 / minutes) if minutes > 0.05 else 0,
        "score": g["score"], "killed": g["killed"], "missed": g["missed"],
        "combo": g["best_combo"], "words": words[:6],
    }
