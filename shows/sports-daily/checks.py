"""What only Bounce Back asks of a script: its cards, a number that fits its card, and one jogging joke at most.

The engine's `scripts.check` reads CARDS and HOOK and does the rest: every text's length, the numbers, the language, the names of a Chinese set.
"""
from __future__ import annotations

import re

from vdlc_shows import scripts

SIDE = {"name": 44, "score": int}
CARDS = {"title": {"title": 44, "subtitle?": 60},   # the most letters each text may have; a Chinese character counts as two
         "score": {"away": SIDE, "home": SIDE, "note?": 70},
         "stat": {"big": 10, "label": 75},
         "list": {"title": 30, "items": (1, 5, 46)}}
HOOK = 34   # letters, counted the same way
BIG = 8   # characters, in problems() below: ten narrow letters are too wide for the card
GAG = re.compile(r"\bjog(?:s|ged|ging|ger)?\b|跑完|晨跑|慢跑", re.I)   # Max has never finished a jog
WORDS = {"en": {"score": "FINAL: {away} {away_score}, {home} {home_score}", "note": " ({note})", "stat": "big number {big}: {label}", "list": "{title}: {items}", "between": "; "},
         "zh": {"score": "全场比分：{away} {away_score}，{home} {home_score}", "note": "（{note}）", "stat": "大数字 {big}：{label}", "list": "{title}：{items}", "between": "；"}}


def problems(script: dict, facts: dict, language: str) -> list[str]:
    found = [f"segment {i} card big must be at most {BIG} characters (5 in Chinese)" for i, segment in enumerate(script["segments"], 1)
             if segment["card"]["type"] == "stat" and len(segment["card"]["big"]) > BIG]
    gags = [where for where, text in scripts.texts(script) if where != "logline" and GAG.search(text)]
    return found + ([f"the jogging gag is used {len(gags)} times ({', '.join(gags)}); keep one at most and write new jokes for the rest"] if len(gags) > 1 else [])


def describe(card: dict, language: str) -> str:
    """The card in words, for the script book."""
    says, kind = WORDS[language], card["type"]
    if kind == "score":
        text = says["score"].format(away=card["away"]["name"], away_score=card["away"]["score"], home=card["home"]["name"], home_score=card["home"]["score"])
        return text + (says["note"].format(note=card["note"]) if card.get("note") else "")
    if kind == "stat":
        return says["stat"].format(**card)
    if kind == "list":
        return says["list"].format(title=card["title"], items=says["between"].join(card["items"]))
    return " / ".join(card[key] for key in ("title", "subtitle") if card.get(key))
