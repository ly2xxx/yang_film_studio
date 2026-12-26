"""What only Bounce Back asks of a script: its cards, a number that fits its card, and jokes that don't repeat themselves.

The engine's `scripts.check` reads CARDS and HOOK and does the rest: every text's length, the numbers, the language, the names of a Chinese set.
"""
from __future__ import annotations

import re
import string
import unicodedata

from vdlc_shows import scripts

SIDE = {"name": 44, "score": int}
CARDS = {"title": {"title": 44, "subtitle?": 60},   # the most letters each text may have; a Chinese character counts as two
         "score": {"away": SIDE, "home": SIDE, "note?": 70},
         "stat": {"big": 10, "label": 75},
         "list": {"title": 30, "items": (1, 5, 46)}}
HOOK = 34   # letters, counted the same way
BIG = 8   # characters, in problems() below: ten narrow letters are too wide for the card
GAG = re.compile(r"\bjog(?:s|ged|ging|ger)?\b|跑完|晨跑|慢跑", re.I)   # Max has never finished a jog
SINCE = "2026-12-24T16:00Z"   # sets written before the rule on turns keep theirs
TURNS = 2   # how many "That's not a team; that's a carol service" jokes a set may have
TURN = {"en": re.compile(r"(?:['’]s|['’]re|\b(?:is|are|was|were)) not\b[^.!?;,:—–]*[.!?;,:—–]+\s*(?:that|it|this|he|she|they)(?:['’]s|['’]re| is| are| was| were)\b"
                         r"|\b(?:is|are|was|were)n['’]t\b[^.!?;,:—–]*[.!?;,:—–]+\s*(?:that|it|this|he|she|they)(?:['’]s|['’]re| is| are| was| were)\b", re.I),
        "zh": re.compile(r"(?<!是)不是[^。！？；，,—]+[。；，,—]+\s*(?:而|这|那|它|他|她|就)?(?:是|叫)(?!不是)")}
CLEAR = "2026-12-27T00:00Z"   # sets written before the rule on titles keep theirs
TITLE = 60   # letters: a list of videos on a phone shows no more
NAME = re.compile(r"(?<=[\w,] )[^\W\d_][\w’'-]{2,}")   # a word inside a sentence, where only a name has a capital
CALENDAR = set("january february march april may june july august september october november december monday tuesday wednesday thursday friday saturday sunday christmas".split())
WORDS = {"en": {"score": "FINAL: {away} {away_score}, {home} {home_score}", "note": " ({note})", "stat": "big number {big}: {label}", "list": "{title}: {items}", "between": "; "},
         "zh": {"score": "全场比分：{away} {away_score}，{home} {home_score}", "note": "（{note}）", "stat": "大数字 {big}：{label}", "list": "{title}：{items}", "between": "；"}}


def _words(text: str) -> set[str]:
    """Its words in small letters, without accents and without "'s"."""
    bare = "".join(letter for letter in unicodedata.normalize("NFKD", text) if not unicodedata.combining(letter)).casefold().replace("’", "'")
    return {re.sub(r"'s$|'$", "", word) for word in re.findall(r"[\w']+", bare)}


def _names(facts: dict) -> set[str]:
    """The names in the news: people, clubs, places and competitions."""
    lines = [line for section in facts.get("sections") or [] for line in section["lines"]]
    return {word for line in lines for name in NAME.findall(line) if name[0].isupper() for word in _words(name)} - CALENDAR


def _title_problems(title: str, facts: dict) -> list[str]:
    """What keeps a title from telling the story to people who haven't heard of it."""
    def unclear(text: str) -> bool: return bool(names) and not names & _words(text)
    names, pitch = _names(facts), " ".join(str((facts.get("story") or {}).get("title") or "").split())
    found = [f"title has {len(title)} letters; at most {TITLE}"] if len(title) > TITLE else []
    if title.isupper():
        found.append("title must not be in capitals")
    if unclear(title):
        found.append("title must say who the story is about, by a name that is in the facts, and what happened"
                     + (f', such as "{string.capwords(pitch) if pitch.isupper() else pitch}"' if pitch and len(pitch) <= TITLE and not unclear(pitch) else ""))
    return found


def problems(script: dict, facts: dict, language: str) -> list[str]:
    found = [f"segment {i} card big must be at most {BIG} characters (5 in Chinese)" for i, segment in enumerate(script["segments"], 1)
             if segment["card"]["type"] == "stat" and len(segment["card"]["big"]) > BIG]
    gags = [where for where, text in scripts.texts(script) if where != "logline" and GAG.search(text)]
    if len(gags) > 1:
        found.append(f"the jogging gag is used {len(gags)} times ({', '.join(gags)}); keep one at most and write new jokes for the rest")
    turns = [where for where, text in scripts.texts(script) if " line " in where for _ in TURN[language].findall(text)]
    if len(turns) > TURNS and str(facts.get("fetched") or SINCE) >= SINCE:
        found.append(f"""the joke "that's not X, that's Y" (不是X，是Y) is used {len(turns)} times ({', '.join(turns)}); keep {TURNS} at most. """
                     "Write a different kind of joke for the rest, from Max's own life where you can")
    if language == "en" and str(facts.get("fetched") or CLEAR) >= CLEAR:
        found += _title_problems(script["title"], facts)
    return found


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
