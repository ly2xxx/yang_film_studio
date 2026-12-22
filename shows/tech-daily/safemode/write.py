"""Norbert's sets: the script checked against its facts, so nothing on the stage is made up."""
from __future__ import annotations

import re

from . import numbers, timing

MOODS = {"happy", "excited", "shock", "deadpan"}
BEATS = ("laugh", "applause", "cheer", "groan", "gasp", "rimshot", "trombone", "error chime", "dial-up")
BORROWED = ("bazinga", "have you tried turning it off and on", "that's my spot", "moss", "sheldon", "the it crowd", "it crowd",
            "the big bang theory", "big bang theory")   # other shows' names and catchphrases
CARD_LIMITS = {"title": {"title": 28, "subtitle": 80}, "stat": {"title": 28, "big": 7, "label": 60}, "list": {"title": 28}, "versus": {"title": 28}}
SIDE_LIMITS = {"name": 14, "value": 7}
ITEM_LIMIT, BUTTON_LIMIT, HOOK_LIMIT = 30, 14, 40   # all in letters, spaces included
SEGMENTS, LINES, ITEMS, END_LINES = (6, 9), (1, 4), (2, 4), (1, 3)
SECONDS = (120, 185)
NAME = re.compile(r"\b[A-Z][A-Za-z'’-]*\b")
COMMON = set("""I I'm I've I'd I'll A An And Are Aloud As At Back Be Because But Can Comment Did Do Does Even Every Everybody Everyone For From
Good Evening He Her Here His House How However If In Is It It's Its Just Let Look Ma'am Madam Maybe My Never No Nobody Not Nothing Now Of Oh On Once
One Or Our Perhaps Please Rule Safe Mode She Sir So Some Somebody Someone Sorry Thank That That's The Their Then There These They This Those To Tonight Two
Users Wait We Welcome Well What When Where Which Who Why Will With Would Yes You You're Your""".split())   # words that only open a sentence


def _strings(value: object) -> list[str]:
    """Every text inside a value, however deep."""
    if isinstance(value, str):
        return [value]
    inside = value.values() if isinstance(value, dict) else value if isinstance(value, list) else []
    return [text for item in inside for text in _strings(item)]


def _dicts(value: object) -> list[tuple[int, dict]]:
    """(position from 1, item) for the items of a list that are objects."""
    return [(i, item) for i, item in enumerate(value, 1) if isinstance(item, dict)] if isinstance(value, list) else []


def _seen(script: dict) -> list[tuple[str, str]]:
    """(where, text) for every text a viewer sees or hears."""
    parts = [(key, script.get(key)) for key in ("title", "logline", "end_card")]
    for i, segment in _dicts(script.get("segments")):
        parts.append((f"segment {i} hook", segment.get("hook")))
        card = segment.get("card")
        if isinstance(card, dict):
            parts += [(f"segment {i} card {key}", value) for key, value in card.items() if key != "type"]
        parts += [(f"segment {i} line {j} text", line.get("text")) for j, line in _dicts(segment.get("lines"))]
    return [(where, text) for where, value in parts for text in _strings(value)]


def _words_only(text: str) -> str:
    """Lower case, with one space for anything that isn't a letter or a digit, so no comma or curly quote hides a phrase."""
    return f" {' '.join(re.findall(r'[a-z0-9]+', text.lower()))} "


def _sections(facts: object) -> list[str]:
    """What the feeds said: the only proof. The day after a title counts as its year, or its 12 and 21 would pass as facts."""
    sections = facts.get("sections") if isinstance(facts, dict) else None
    return [re.sub(r"\((\d{4})-\d\d-\d\d\)$", r"(\1)", text) for _, section in _dicts(sections)
            for text in _strings([section.get("title"), section.get("lines")])]


def _seconds(script: dict) -> float | None:
    """The set's length, or None when its lines can't be timed."""
    try:
        rows = timing.timeline(script)
        return rows[-1]["start"] + rows[-1]["seconds"] if rows else 0.0
    except (AttributeError, TypeError, ValueError):
        return None


def _count(value: object, limits: tuple[int, int], where: str, what: str) -> list[str]:
    low, high = limits
    return [] if isinstance(value, list) and low <= len(value) <= high else [f"{where} must be a list of {low} to {high} {what}"]


def _text(value: object, where: str, limit: int | None = None) -> list[str]:
    if not isinstance(value, str) or not value.strip():
        return [f"{where} must be text"]
    return [f"{where} has {len(value)} letters; at most {limit}"] if limit and len(value) > limit else []


def _card(card: object, where: str) -> list[str]:
    if not isinstance(card, dict):
        return [f"{where} must be an object"]
    kind = card.get("type")
    if not isinstance(kind, str) or kind not in CARD_LIMITS:
        return [f"{where} type must be one of {', '.join(CARD_LIMITS)}"]
    problems = [problem for key, limit in CARD_LIMITS[kind].items() for problem in _text(card.get(key), f"{where} {key}", limit)]
    if kind == "list":
        items = card.get("items")
        problems += _count(items, ITEMS, f"{where} items", "texts")
        problems += [problem for i, item in enumerate(items if isinstance(items, list) else [], 1) for problem in _text(item, f"{where} item {i}", ITEM_LIMIT)]
    if kind == "versus":
        for side in ("left", "right"):
            value = card.get(side)
            problems += [problem for key, limit in SIDE_LIMITS.items() for problem in _text(value.get(key), f"{where} {side} {key}", limit)] \
                if isinstance(value, dict) else [f"{where} {side} must be an object with a name and a value"]
    return problems + (_text(card["button"], f"{where} button", BUTTON_LIMIT) if "button" in card else [])


def _line(line: object, where: str) -> list[str]:
    if not isinstance(line, dict):
        return [f"{where} must be an object"]
    problems = _text(line.get("text"), f"{where} text")
    if not isinstance(line.get("mood"), str) or line["mood"] not in MOODS:
        problems.append(f"{where} mood must be one of {', '.join(sorted(MOODS))}")
    if "direction" in line:
        problems += _text(line["direction"], f"{where} direction")
    if "beat" in line:
        beat = line["beat"]
        if not isinstance(beat, str):
            problems.append(f"{where} beat must be words, not a number")
        elif not any(word in beat.casefold() for word in BEATS):
            problems.append(f"{where} beat must contain one of BEATS: {', '.join(BEATS)}")
    return problems


def _segment(segment: object, where: str) -> list[str]:
    if not isinstance(segment, dict):
        return [f"{where} must be an object"]
    problems = _text(segment.get("name"), f"{where} name") + _text(segment.get("hook"), f"{where} hook", HOOK_LIMIT)
    hook = segment.get("hook")
    if isinstance(hook, str) and hook.isupper() and " " in hook.strip():
        problems.append(f"{where} hook must be in sentence case, not capitals")
    lines = segment.get("lines")
    problems += _card(segment.get("card"), f"{where} card") + _count(lines, LINES, f"{where} lines", "lines")
    return problems + [problem for j, line in enumerate(lines if isinstance(lines, list) else [], 1) for problem in _line(line, f"{where} line {j}")]


def check(script: dict, facts: dict) -> tuple[list[str], list[str]]:
    """(problems the model must fix, capitalised words the facts don't have, for a person to read)."""
    if not isinstance(script, dict):
        return ["script must be an object"], []
    end, segments = script.get("end_card"), script.get("segments")
    problems = _text(script.get("title"), "title") + _text(script.get("logline"), "logline") + _count(end, END_LINES, "end_card", "lines")
    problems += [problem for i, text in enumerate(end if isinstance(end, list) else [], 1) for problem in _text(text, f"end_card line {i}")]
    problems += _count(segments, SEGMENTS, "segments", "segments")
    problems += [problem for i, segment in enumerate(segments if isinstance(segments, list) else [], 1) for problem in _segment(segment, f"segment {i}")]

    seconds = _seconds(script)
    if seconds is not None and not SECONDS[0] <= seconds <= SECONDS[1]:
        problems.append(f"the set runs about {seconds:.0f} seconds; it must run {SECONDS[0]} to {SECONDS[1]} (about 280 to 370 spoken words with the laughs)")

    proof = _sections(facts)
    known = {number for text in proof for number in numbers.numbers(text)}
    seen = _seen(script)
    problems += [f"{where}: number {number} is not in the facts" for where, text in seen for number in numbers.invented(text, known)]

    everything = [_words_only(text) for text in _strings(script)]
    borrowed = [phrase for phrase in BORROWED if any(_words_only(phrase) in text for text in everything)]
    problems += [f"BORROWED: {phrase!r} belongs to another show; write something of Norbert's own" for phrase in borrowed]

    said = " ".join(proof).lower().replace("’", "'")
    words = [re.sub(r"'s$|'$", "", word.replace("’", "'")) for _, text in seen for word in NAME.findall(text)]
    plain = COMMON | {word.capitalize() for _, text in seen for word in re.findall(r"\b[a-z]+\b", text)} | {word.capitalize() for word in numbers.WORDS}
    return problems, [word for word in dict.fromkeys(words) if word not in plain and not re.search(rf"\b{re.escape(word.lower())}\b", said)]
