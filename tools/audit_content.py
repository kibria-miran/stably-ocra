#!/usr/bin/env python3
"""Print content and level-coverage metrics for Wortfall.

Counts are taken from words.json, sentences.py and the actual level pools in
levels.py — so a word only counts as "in the game" if it is in a level.

Usage:
    python3 tools/audit_content.py
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import levels          # noqa: E402
import mnemonics        # noqa: E402
import sentences        # noqa: E402


def headword(de: str) -> str:
    de = de.strip()
    parts = de.split(" ", 1)
    if len(parts) == 2 and parts[0] in ("der", "die", "das"):
        de = parts[1]
    return de.strip().lower()


def main() -> None:
    data = json.loads((ROOT / "words.json").read_text(encoding="utf-8"))
    source = Counter(headword(e["de"]) for e in data if isinstance(e, dict) and e.get("de"))

    word_items = [it for m in levels.SECTIONS["words"].values() for it in m["items"]]
    in_levels = Counter(it[1].strip().lower() for it in word_items)
    uncovered = {k: n - in_levels.get(k, 0) for k, n in source.items() if n > in_levels.get(k, 0)}

    sent_items = [it for m in levels.SECTIONS["sentences"].values() for it in m["items"]]

    print("WORDS")
    print(f"  words.json entries       : {len(data)}")
    print(f"  unique headwords         : {len(source)}")
    print(f"  word-level entries       : {len(word_items)}")
    print(f"  unique words in levels   : {len(in_levels)}")
    print(f"  uncovered unique words   : {len(uncovered)}")
    print("  level sizes              : "
          + ", ".join(str(len(m["items"])) for m in levels.SECTIONS["words"].values()))
    print()
    print("SENTENCES")
    print(f"  sentences.py entries     : {len(sentences.SENTENCES)}")
    print(f"  mnemonics.py entries     : {len(mnemonics.SENTENCES)}")
    print(f"  sentence-level entries   : {len(sent_items)}")
    for n, m in sorted(levels.SECTIONS["sentences"].items()):
        print(f"    level {n:<2}                : {len(m['items'])}")
    print()
    ok = not uncovered and all(len(it) == 5 for it in word_items + sent_items)
    print("COVERAGE:", "OK" if ok else "INCOMPLETE")


if __name__ == "__main__":
    main()
