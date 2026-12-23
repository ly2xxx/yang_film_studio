"""What only Safe Mode asks of a script: its cards, and that Norbert is nobody else."""
from __future__ import annotations

import re

SIDE = {"name": 14, "value": 7}
CARDS = {"title": {"title": 28, "subtitle": 80, "button?": 14},   # the most letters each text may have, spaces included
         "stat": {"title": 28, "big": 7, "label": 60, "button?": 14},
         "list": {"title": 28, "items": (2, 4, 30), "button?": 14},
         "versus": {"title": 28, "left": SIDE, "right": SIDE, "button?": 14}}
HOOK = 40
BORROWED = ("bazinga", "have you tried turning it off and on", "that's my spot", "moss", "sheldon", "the it crowd", "it crowd",
            "the big bang theory", "big bang theory")   # other shows' names and catchphrases


def _strings(value: object) -> list[str]:
    """Every text inside a value, however deep."""
    if isinstance(value, str):
        return [value]
    inside = value.values() if isinstance(value, dict) else value if isinstance(value, list) else []
    return [text for item in inside for text in _strings(item)]


def _words_only(text: str) -> str:
    """Lower case, with one space for anything that isn't a letter or a digit, so no comma or curly quote hides a phrase."""
    return f" {' '.join(re.findall(r'[a-z0-9]+', text.lower()))} "


def problems(script: dict, facts: dict, language: str) -> list[str]:
    found = [f"segment {i} hook must be in sentence case, not capitals" for i, segment in enumerate(script["segments"], 1)
             if segment["hook"].isupper() and " " in segment["hook"].strip()]
    everything = [_words_only(text) for text in _strings(script)]   # the names and directions too
    return found + [f"BORROWED: {phrase!r} belongs to another show; write something of Norbert's own"
                    for phrase in BORROWED if any(_words_only(phrase) in text for text in everything)]


def describe(card: dict, language: str) -> str:
    """The card in words, for the script book."""
    said = {"title": lambda: card["subtitle"], "stat": lambda: f"{card['big']}, {card['label']}", "list": lambda: "; ".join(card["items"]),
            "versus": lambda: " / ".join(f"{card[side]['name']}: {card[side]['value']}" for side in ("left", "right"))}[card["type"]]()
    return f"{card['title']}. {said}" + (f" [{card['button']}]" if card.get("button") else "")
