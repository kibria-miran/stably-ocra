"""Fixed word lists for each difficulty level.

Each level is a tuple of word entries: (article, german, english, urdu_script, urdu_roman).
Words are always presented in this exact order — no randomisation — so each playthrough
of a given level is identical.  Difficulty rises by increasing word length, introducing
articles, and adding more words per level.

Level settings (fall speed, spawn interval) are also defined here and applied by
wortfall.py when launching a level game.
"""

# ---------------------------------------------------------------------------
# Level metadata
# ---------------------------------------------------------------------------
LEVEL_META = {
    1: {
        "name": "Level 1 – Basics",
        "description": "Greetings, numbers 1–10, pronouns, basic colors",
        "fall_speed_mult": 0.60,   # multiplied onto FALL_SPEED constant
        "spawn_interval": 4.0,     # seconds between word spawns
        "max_words": 4,
    },
    2: {
        "name": "Level 2 – Every Day",
        "description": "Family, common food & drink, household animals",
        "fall_speed_mult": 0.75,
        "spawn_interval": 3.5,
        "max_words": 5,
    },
    3: {
        "name": "Level 3 – Actions & Qualities",
        "description": "Common verbs and adjectives",
        "fall_speed_mult": 0.90,
        "spawn_interval": 3.0,
        "max_words": 5,
    },
    4: {
        "name": "Level 4 – Out & About",
        "description": "Places, body parts, time words, transport",
        "fall_speed_mult": 1.10,
        "spawn_interval": 2.5,
        "max_words": 6,
    },
    5: {
        "name": "Level 5 – Advanced",
        "description": "School, work, technology, prepositions & connectors",
        "fall_speed_mult": 1.30,
        "spawn_interval": 2.0,
        "max_words": 6,
    },
}

NUM_LEVELS = len(LEVEL_META)

# ---------------------------------------------------------------------------
# Word lists  (article, german, english, urdu_script, urdu_roman)
# ---------------------------------------------------------------------------

LEVEL_1_WORDS = [
    # greetings
    ("", "Hallo",           "hello",            "ہیلو",     "hello"),
    ("", "Tschüss",         "bye",               "الوداع",   "alwida"),
    ("", "Danke",           "thank you",         "شکریہ",    "shukriya"),
    ("", "Bitte",           "please",            "مہربانی",  "meharbani"),
    ("", "Ja",              "yes",               "ہاں",      "haan"),
    ("", "Nein",            "no",                "نہیں",     "nahin"),
    ("", "Entschuldigung",  "excuse me",         "معاف کریں","maaf karein"),
    # pronouns
    ("", "ich",             "I",                 "میں",      "main"),
    ("", "du",              "you",               "تم",       "tum"),
    ("", "er",              "he",                "وہ",       "woh"),
    ("", "sie",             "she",               "وہ",       "woh"),
    ("", "wir",             "we",                "ہم",       "hum"),
    ("", "ihr",             "you (plural)",      "تم لوگ",   "tum log"),
    # numbers 1–10
    ("", "eins",            "one",               "ایک",      "aik"),
    ("", "zwei",            "two",               "دو",       "do"),
    ("", "drei",            "three",             "تین",      "teen"),
    ("", "vier",            "four",              "چار",      "chaar"),
    ("", "fünf",            "five",              "پانچ",     "paanch"),
    ("", "sechs",           "six",               "چھ",       "chhah"),
    ("", "sieben",          "seven",             "سات",      "saat"),
    ("", "acht",            "eight",             "آٹھ",      "aath"),
    ("", "neun",            "nine",              "نو",       "nau"),
    ("", "zehn",            "ten",               "دس",       "das"),
    # basic colors
    ("", "rot",             "red",               "لال",      "laal"),
    ("", "blau",            "blue",              "نیلا",     "neela"),
    ("", "grün",            "green",             "ہرا",      "hara"),
    ("", "gelb",            "yellow",            "زرد",      "zard"),
    ("", "schwarz",         "black",             "کالا",     "kaala"),
    ("", "weiß",            "white",             "سفید",     "safed"),
]

LEVEL_2_WORDS = [
    # family
    ("die", "Mutter",       "mother",            "ماں",      "maa"),
    ("der", "Vater",        "father",            "باپ",      "baap"),
    ("der", "Bruder",       "brother",           "بھائی",    "bhai"),
    ("die", "Schwester",    "sister",            "بہن",      "behan"),
    ("das", "Kind",         "child",             "بچہ",      "bacha"),
    ("die", "Familie",      "family",            "خاندان",   "khandan"),
    ("die", "Oma",          "grandma",           "دادی",     "dadi"),
    ("der", "Opa",          "grandpa",           "دادا",     "dada"),
    # animals
    ("die", "Katze",        "cat",               "بلی",      "billi"),
    ("der", "Hund",         "dog",               "کتا",      "kutta"),
    ("der", "Vogel",        "bird",              "پرندہ",    "parinda"),
    ("das", "Pferd",        "horse",             "گھوڑا",    "ghora"),
    ("die", "Kuh",          "cow",               "گائے",     "gaaye"),
    # food & drink
    ("das", "Wasser",       "water",             "پانی",     "paani"),
    ("das", "Brot",         "bread",             "روٹی",     "roti"),
    ("die", "Milch",        "milk",              "دودھ",     "doodh"),
    ("der", "Apfel",        "apple",             "سیب",      "saib"),
    ("die", "Banane",       "banana",            "کیلا",     "kela"),
    ("der", "Kaffee",       "coffee",            "کافی",     "coffee"),
    ("der", "Tee",          "tea",               "چائے",     "chai"),
    ("das", "Ei",           "egg",               "انڈہ",     "anda"),
    ("der", "Käse",         "cheese",            "پنیر",     "paneer"),
    ("der", "Fisch",        "fish",              "مچھلی",    "machli"),
    ("das", "Fleisch",      "meat",              "گوشت",     "gosht"),
    ("die", "Suppe",        "soup",              "سوپ",      "soup"),
    ("der", "Kuchen",       "cake",              "کیک",      "cake"),
    ("die", "Butter",       "butter",            "مکھن",     "makhan"),
    ("der", "Zucker",       "sugar",             "چینی",     "cheeni"),
    ("das", "Salz",         "salt",              "نمک",      "namak"),
    ("der", "Saft",         "juice",             "جوس",      "juice"),
]

LEVEL_3_WORDS = [
    # core verbs
    ("", "sein",            "to be",             "ہونا",     "hona"),
    ("", "haben",           "to have",           "رکھنا",    "rakhna"),
    ("", "machen",          "to do/make",        "کرنا",     "karna"),
    ("", "gehen",           "to go",             "جانا",     "jaana"),
    ("", "kommen",          "to come",           "آنا",      "aana"),
    ("", "essen",           "to eat",            "کھانا",    "khana"),
    ("", "trinken",         "to drink",          "پینا",     "peena"),
    ("", "schlafen",        "to sleep",          "سونا",     "sona"),
    ("", "sprechen",        "to speak",          "بولنا",    "bolna"),
    ("", "lernen",          "to learn",          "سیکھنا",   "seekhna"),
    ("", "lesen",           "to read",           "پڑھنا",    "parhna"),
    ("", "schreiben",       "to write",          "لکھنا",    "likhna"),
    ("", "spielen",         "to play",           "کھیلنا",   "khelna"),
    ("", "arbeiten",        "to work",           "کام کرنا", "kaam karna"),
    ("", "kaufen",          "to buy",            "خریدنا",   "kharidna"),
    ("", "sehen",           "to see",            "دیکھنا",   "dekhna"),
    ("", "wohnen",          "to live (reside)",  "رہنا",     "rehna"),
    ("", "helfen",          "to help",           "مدد کرنا", "madad karna"),
    ("", "lieben",          "to love",           "محبت کرنا","mohabbat karna"),
    ("", "warten",          "to wait",           "انتظار کرنا","intezar karna"),
    # adjectives
    ("", "gut",             "good",              "اچھا",     "achha"),
    ("", "schlecht",        "bad",               "برا",      "bura"),
    ("", "groß",            "big",               "بڑا",      "bara"),
    ("", "klein",           "small",             "چھوٹا",    "chhota"),
    ("", "neu",             "new",               "نیا",      "naya"),
    ("", "alt",             "old",               "پرانا",    "purana"),
    ("", "schön",           "beautiful",         "خوبصورت",  "khubsoorat"),
    ("", "heiß",            "hot",               "گرم",      "garam"),
    ("", "kalt",            "cold",              "ٹھنڈا",    "thanda"),
    ("", "schnell",         "fast",              "تیز",      "tez"),
    ("", "langsam",         "slow",              "آہستہ",    "aahista"),
    ("", "müde",            "tired",             "تھکا",     "thaka"),
    ("", "hungrig",         "hungry",            "بھوکا",    "bhooka"),
    ("", "glücklich",       "happy",             "خوش",      "khush"),
    ("", "traurig",         "sad",               "اداس",     "udaas"),
]

LEVEL_4_WORDS = [
    # places
    ("die", "Schule",       "school",            "اسکول",    "school"),
    ("die", "Stadt",        "city",              "شہر",      "shehar"),
    ("das", "Land",         "country",           "ملک",      "mulk"),
    ("das", "Restaurant",   "restaurant",        "ریستوران", "restaurant"),
    ("das", "Hotel",        "hotel",             "ہوٹل",     "hotel"),
    ("das", "Krankenhaus",  "hospital",          "اسپتال",   "aspatal"),
    ("die", "Apotheke",     "pharmacy",          "دوائی گھر","dawai ghar"),
    ("die", "Bank",         "bank",              "بینک",     "bank"),
    ("der", "Park",         "park",              "پارک",     "park"),
    ("die", "Kirche",       "church",            "گرجا گھر", "girja ghar"),
    ("die", "Moschee",      "mosque",            "مسجد",     "masjid"),
    # body
    ("der", "Kopf",         "head",              "سر",       "sar"),
    ("die", "Hand",         "hand",              "ہاتھ",     "haath"),
    ("das", "Auge",         "eye",               "آنکھ",     "aankh"),
    ("das", "Ohr",          "ear",               "کان",      "kaan"),
    ("die", "Nase",         "nose",              "ناک",      "naak"),
    ("der", "Mund",         "mouth",             "منہ",      "munh"),
    ("der", "Fuß",          "foot",              "پاؤں",     "paaon"),
    ("der", "Arm",          "arm",               "بازو",     "baazoo"),
    ("das", "Herz",         "heart",             "دل",       "dil"),
    # time
    ("der", "Tag",          "day",               "دن",       "din"),
    ("die", "Nacht",        "night",             "رات",      "raat"),
    ("der", "Morgen",       "morning",           "صبح",      "subah"),
    ("der", "Abend",        "evening",           "شام",      "shaam"),
    ("die", "Woche",        "week",              "ہفتہ",     "hafta"),
    ("der", "Monat",        "month",             "مہینہ",    "mahina"),
    ("das", "Jahr",         "year",              "سال",      "saal"),
    ("die", "Stunde",       "hour",              "گھنٹہ",    "ghanta"),
    ("die", "Minute",       "minute",            "منٹ",      "minute"),
    # transport
    ("das", "Auto",         "car",               "گاڑی",     "gaari"),
    ("der", "Zug",          "train",             "ریل گاڑی", "rail gaari"),
    ("der", "Bus",          "bus",               "بس",       "bus"),
    ("das", "Fahrrad",      "bicycle",           "سائیکل",   "cycle"),
    ("das", "Flugzeug",     "airplane",          "جہاز",     "jahaz"),
    ("der", "Bahnhof",      "train station",     "ریلوے اسٹیشن","railway station"),
    ("der", "Flughafen",    "airport",           "ہوائی اڈہ","hawai adda"),
]

LEVEL_5_WORDS = [
    # school
    ("die", "Schule",       "school",            "اسکول",    "school"),
    ("die", "Klasse",       "class",             "جماعت",    "jamaat"),
    ("die", "Prüfung",      "exam",              "امتحان",   "imtihaan"),
    ("die", "Hausaufgabe",  "homework",          "گھر کا کام","ghar ka kaam"),
    ("die", "Sprache",      "language",          "زبان",     "zubaan"),
    ("das", "Wort",         "word",              "لفظ",      "lafz"),
    ("der", "Satz",         "sentence",          "جملہ",     "jumla"),
    ("die", "Bibliothek",   "library",           "کتب خانہ", "kutub khana"),
    ("der", "Unterricht",   "lesson/class",      "سبق",      "sabaq"),
    # work
    ("die", "Arbeit",       "work",              "کام",      "kaam"),
    ("der", "Beruf",        "job",               "پیشہ",     "pesha"),
    ("das", "Büro",         "office",            "دفتر",     "daftar"),
    ("der", "Chef",         "boss",              "باس",      "boss"),
    ("der", "Kollege",      "colleague",         "ساتھی",    "saathi"),
    ("die", "Firma",        "company",           "کمپنی",    "company"),
    ("das", "Gehalt",       "salary",            "تنخواہ",   "tankhwah"),
    ("die", "Bewerbung",    "job application",   "درخواست",  "darkhwast"),
    # technology
    ("das", "Handy",        "mobile phone",      "موبائل",   "mobile"),
    ("der", "Computer",     "computer",          "کمپیوٹر",  "computer"),
    ("der", "Laptop",       "laptop",            "لیپ ٹاپ",  "laptop"),
    ("das", "Internet",     "internet",          "انٹرنیٹ",  "internet"),
    ("die", "E-Mail",       "email",             "ای میل",   "email"),
    ("die", "Nachricht",    "message",           "پیغام",    "paigham"),
    ("das", "Passwort",     "password",          "پاسورڈ",   "password"),
    ("der", "Bildschirm",   "screen",            "سکرین",    "screen"),
    ("die", "Tastatur",     "keyboard",          "کی بورڈ",  "keyboard"),
    ("die", "Webseite",     "website",           "ویب سائٹ", "website"),
    # prepositions
    ("", "in",              "in",                "میں",      "mein"),
    ("", "auf",             "on",                "پر",       "par"),
    ("", "mit",             "with",              "کے ساتھ",  "ke saath"),
    ("", "von",             "from/of",           "سے",       "se"),
    ("", "für",             "for",               "کے لیے",   "ke liye"),
    ("", "nach",            "to/after",          "کے بعد",   "ke baad"),
    ("", "über",            "over/about",        "کے اوپر",  "ke upar"),
    ("", "unter",           "under",             "کے نیچے",  "ke neeche"),
    # connectors
    ("", "und",             "and",               "اور",      "aur"),
    ("", "aber",            "but",               "لیکن",     "lekin"),
    ("", "oder",            "or",                "یا",       "ya"),
    ("", "weil",            "because",           "کیونکہ",   "kyunke"),
    ("", "wenn",            "if/when",           "جب",       "jab"),
    ("", "also",            "so/therefore",      "لہذا",     "lehaza"),
]

# Map level number → word list
LEVEL_WORDS = {
    1: LEVEL_1_WORDS,
    2: LEVEL_2_WORDS,
    3: LEVEL_3_WORDS,
    4: LEVEL_4_WORDS,
    5: LEVEL_5_WORDS,
}

# ---------------------------------------------------------------------------
# Word levels 6+ — built from word_store (single-pass cached 109k words.json)
# ---------------------------------------------------------------------------
import word_store as _ws
from sentences import SENTENCES as _SENTENCES
import mnemonics as _mn

_LEVEL_SIZE = 60

_taken = {e[1].lower() for words in LEVEL_WORDS.values() for e in words}
_EXTRA = [
    ("Level 6 – Calendar & Numbers", "Weekdays, months, seasons, bigger numbers",
     ("weekdays", "months", "seasons", "numbers")),
    ("Level 7 – Home & Clothes", "Rooms, furniture, things you wear",
     ("home", "clothes")),
    ("Level 8 – Food & Nature", "More food, animals, weather and landscape",
     ("food", "animals", "nature")),
    ("Level 9 – Work & Travel", "Jobs, shopping, trips, free time",
     ("work", "travel", "shopping", "leisure")),
    ("Level 10 – People & Society", "Professions, family, society, abstract nouns",
     ("people", "family", "abstract", "society")),
    ("Level 11 – Body & Health", "Body parts, health, illness, medicine",
     ("body", "health")),
    ("Level 12 – Study & Office", "School, university, office, technology",
     ("school", "education", "work", "technology")),
    ("Level 13 – Tools & Objects", "Everyday objects, tools, shopping items",
     ("objects", "shopping", "everyday")),
    ("Level 14 – Qualities & Actions", "Adjectives, adverbs and extra verbs",
     ("adjectives", "adverbs", "verbs", "grammar")),
]
for _i, (_name, _desc, _cats) in enumerate(_EXTRA, start=6):
    _words = _ws.words_for_categories(_cats, limit=_LEVEL_SIZE, taken=_taken)
    if len(_words) >= 10:
        LEVEL_META[_i] = {"name": _name, "description": _desc,
                          "fall_speed_mult": min(1.30 + 0.08 * (_i - 5), 2.0),
                          "spawn_interval": 2.0, "max_words": 6}
        LEVEL_WORDS[_i] = _words

# ---------------------------------------------------------------------------
# CEFR band levels 15–20 (sampled from 109k words.json for fast startup)
# ---------------------------------------------------------------------------
_next_level = max(LEVEL_META) + 1
for _idx, _cefr in enumerate(_ws.CEFR_ORDER):
    _words = _ws.sample_words(cat=_cefr, n=_LEVEL_SIZE, seed=42 + _idx)
    if len(_words) < 10:
        continue
    _label = _ws.CEFR_LABELS[_cefr]
    _total = len(_ws.words_for_category(_cefr))
    LEVEL_META[_next_level] = {
        "name": f"Level {_next_level} – {_label}",
        "description": f"Sampled from {_total:,} {_cefr.replace('_', ' ').upper()} words",
        "fall_speed_mult": min(0.80 + 0.14 * _idx, 1.85),
        "spawn_interval": max(1.8, 3.0 - 0.2 * _idx),
        "max_words": min(6, 4 + (_idx // 2)),
        "category": _cefr,
    }
    LEVEL_WORDS[_next_level] = _words
    _next_level += 1

# ---------------------------------------------------------------------------
# Popular topic levels (drawn from the full 109k vocabulary)
# ---------------------------------------------------------------------------
_TOPIC_LEVELS = [
    ("science", "Science", "Physics, chemistry, biology & research"),
    ("finance", "Finance", "Money, banking, markets & economics"),
    ("law", "Law", "Legal terms, rights & justice"),
    ("business", "Business", "Management, trade & commerce"),
    ("geography", "Geography", "Places, terrain & countries"),
    ("weather", "Weather", "Climate, sky & conditions"),
    ("communication", "Communication", "Media, speech & language"),
    ("city", "City", "Urban life, buildings & transit"),
    ("art", "Art & Culture", "Music, painting, literature & film"),
]
for _cat, _title, _desc in _TOPIC_LEVELS:
    _words = _ws.sample_words(cat=_cat, n=_LEVEL_SIZE, seed=100 + _next_level)
    if len(_words) < 10:
        continue
    LEVEL_META[_next_level] = {
        "name": f"Level {_next_level} – {_title}",
        "description": _desc,
        "fall_speed_mult": min(1.10 + 0.04 * (_next_level - 15), 1.9),
        "spawn_interval": 2.1,
        "max_words": 6,
        "category": _cat,
    }
    LEVEL_WORDS[_next_level] = _words
    _next_level += 1

NUM_LEVELS = len(LEVEL_META)


def build_category_level(cat, n=_LEVEL_SIZE, seed=None):
    """Build a playable level dict on demand for any category in words.json."""
    items = _ws.sample_words(cat=cat, n=n, seed=seed)
    if not items:
        return None
    label = _ws.CEFR_LABELS.get(cat, cat.replace("_", " ").title())
    return {
        "name": f"{label} ({len(items)} words)",
        "description": f"Random mix from {cat.replace('_', ' ')}",
        "fall_speed_mult": 1.0,
        "spawn_interval": 2.4,
        "max_words": 5,
        "items": items,
        "category": cat,
    }

# ---------------------------------------------------------------------------
# Sentence levels
# ---------------------------------------------------------------------------
_MERK = [("", s[0], s[1], "", s[2]) for s in _mn.SENTENCES]
SENTENCE_LEVELS = {
    1: ("Level 1 – Simple Actions", "I / you / we + eat, drink, go, come, sleep",
        list(_SENTENCES[:60])),
    2: ("Level 2 – Is & Are", "The house is big, I am a man, this is a dog",
        list(_SENTENCES[60:120])),
    3: ("Level 3 – Real Phrases", "Everyday phrases with Merkhilfe sound-alikes (? for help)",
        _MERK),
    4: ("Level 4 – Mixed Practice", "All remaining generated sentences",
        list(_SENTENCES[120:])),
}

import modules as _modules

for _n, _mod in enumerate(_modules.MODULES, start=len(SENTENCE_LEVELS) + 1):
    SENTENCE_LEVELS[_n] = (f"Level {_n} – {_mod[0]}", _mod[1], _mod[2])

# ---------------------------------------------------------------------------
# Hierarchy used by the menu:  words -> level 1..N,  sentences -> level 1..M
# ---------------------------------------------------------------------------
SECTIONS = {"words": {}, "sentences": {}}
for _n, _m in LEVEL_META.items():
    SECTIONS["words"][_n] = dict(_m, items=LEVEL_WORDS[_n])
for _n, (_name, _desc, _items) in SENTENCE_LEVELS.items():
    SECTIONS["sentences"][_n] = {"name": _name, "description": _desc,
                                 "fall_speed_mult": min(0.8 + 0.1 * _n, 1.1),
                                 "spawn_interval": max(4.0, 6.0 - 0.5 * _n),
                                 "max_words": 2 if _n == 1 else 3,
                                 "items": _items}

import extras as _extras

for _name, _desc, _items in _extras.EXTRA_LEVELS:
    _n = max(SECTIONS["words"]) + 1
    SECTIONS["words"][_n] = {"name": f"Level {_n} - {_name}", "description": _desc, "items": _extras._w(_items),
                             "fall_speed_mult": 0.8, "spawn_interval": 2.0, "max_words": 1}

# ---------------------------------------------------------------------------
# All remaining words from words.json — chunked into playable menu boxes
# ---------------------------------------------------------------------------
_EXTRA_BOX_SIZE = 60
_used_words = {
    item[1].lower()
    for _m in SECTIONS["words"].values()
    for item in _m["items"]
}
_next_box = max(SECTIONS["words"]) + 1
for _cat, _count in _ws.categories():
    _label = _ws.CEFR_LABELS.get(_cat, _cat.replace("_", " ").title())
    _raw_items = _ws.words_for_category(_cat)
    _remaining = []
    for _item in _raw_items:
        _key = _item[1].lower()
        if _key in _used_words:
            continue
        _used_words.add(_key)
        _remaining.append(_item)
    if not _remaining:
        continue
    _parts = (_len := len(_remaining)) // _EXTRA_BOX_SIZE + (1 if _len % _EXTRA_BOX_SIZE else 0)
    for _p in range(_parts):
        _chunk = _remaining[_p * _EXTRA_BOX_SIZE : (_p + 1) * _EXTRA_BOX_SIZE]
        _part_suffix = f" {_p + 1}/{_parts}" if _parts > 1 else ""
        SECTIONS["words"][_next_box] = {
            "name": f"Level {_next_box} – {_label}{_part_suffix}",
            "description": f"{_label} vocabulary from words.json (part {_p + 1} of {_parts})",
            "fall_speed_mult": min(1.0 + 0.02 * (_p % 15), 1.6),
            "spawn_interval": 2.2,
            "max_words": 5,
            "items": _chunk,
            "category": _cat,
        }
        _next_box += 1
NUM_LEVELS = len(SECTIONS["words"])
