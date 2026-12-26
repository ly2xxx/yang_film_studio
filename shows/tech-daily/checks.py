"""What only Safe Mode asks of a script: its cards, the story in one sentence, and that Norbert is nobody else."""
from __future__ import annotations

import re

from . import sources

SIDE = {"name": 14, "value": 7}
CARDS = {"title": {"title": 28, "subtitle": 80, "button?": 14},   # the most letters each text may have, spaces included
         "stat": {"title": 28, "big": 7, "label": 60, "button?": 14},
         "list": {"title": 28, "items": (2, 4, 30), "button?": 14},
         "versus": {"title": 28, "left": SIDE, "right": SIDE, "button?": 14}}
HOOK = 40
BANNER = 120   # letters of the story's one sentence, at the top of the screen
CLEAR = "2026-12-27T00:00Z"   # sets written before the rule on titles keep theirs
TITLE = 60   # letters: a list of videos on a phone shows no more
SOURCES = tuple(site.name for site in sources.SITES)   # a paused one too: its old episodes keep their banner
WORD = re.compile(r"[^\W\d_][\w’'-]*")
CALENDAR = {"January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December",
            "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday", "Christmas"}   # capitals, but nobody's name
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


def _allowed_sources(facts: dict) -> list[str]:
    """The sources this story came from, in the order of the facts."""
    return list(dict.fromkeys(section["title"].split(": ", 1)[0] for section in facts["sections"] if ": " in section["title"]))


def banner(logline: str) -> tuple[str, str] | None:
    """(the source, the sentence) from "Ars Technica: One plain sentence.", or None for a summary that isn't made for the banner."""
    for source in SOURCES:
        prefix = f"{source}: "
        if logline.startswith(prefix):
            sentence = logline[len(prefix):]
            return (source, sentence) if 1 <= len(sentence) <= BANNER else None
    return None


def _bare(word: str) -> str:
    """The name in a word: "Google" in "Google's" and "Google-owned", "AI" in "AI-powered", but all of "GPT-5"."""
    return re.sub(r"['’]s$|-[^\W\dA-Z_].*$", "", word)


def _names(text: str) -> list[str]:
    """The words with a capital inside a sentence, where only names have one."""
    out = []
    for found in WORD.finditer(text):
        before = text[:found.start()].rstrip()
        if found[0][0].isupper() and before and before[-1] not in ".!?:…“\"‘'([{":
            out.append(_bare(found[0]))
    return out


def first_name(sentence: str, facts: dict) -> str:
    """The first name of 3 letters or more in the banner's sentence, or "". Its first word is one when the facts have it inside a sentence."""
    sentence = (banner(sentence) or ("", sentence))[1]   # the whole logline is fine too
    known = {name for section in facts["sections"] for line in section["lines"] for name in _names(line)} | set(_names(sentence))
    return next((name for name in map(_bare, WORD.findall(sentence)) if sum(map(str.isalpha, name)) >= 3 and name in known - CALENDAR and name.lower() != "norbert"), "")


def _opening_problems(script: dict, facts: dict) -> list[str]:
    """The first two lines say who the story is about: a viewer can't laugh about somebody they haven't met."""
    known = banner(script["logline"])
    name = first_name(known[1], facts) if known else ""
    opening = [line["text"] for segment in script["segments"] for line in segment["lines"]][:2]
    if not name or any(_words_only(name) in _words_only(text) for text in opening):
        return []
    return [f"Name {name} in one of the first two lines and say what happened in plain words."]


def _banner_problems(logline: str, facts: dict) -> list[str]:
    """What keeps the logline from being the banner."""
    found, allowed = [], _allowed_sources(facts)
    if not any(logline.startswith(f"{name}: ") for name in allowed):
        found.append(f"logline must start with one of the sources in the facts, then a colon and a space: {', '.join(allowed)}")
    elif not (sentence := logline.split(": ", 1)[1]).strip():
        found.append("logline has nothing after the source's name: write the story there in one plain sentence")
    elif len(sentence) > BANNER:
        found.append(f"logline sentence is too long: {len(sentence)} letters, but the banner allows at most {BANNER}")
    if " norbert " in _words_only(logline):
        found.append("logline must be only the news and must not contain Norbert")
    return found


def _title_problems(script: dict, facts: dict) -> list[str]:
    """What keeps the title from telling the story to people who haven't heard of it. Beside the banner, the story's own title on the day's list is plain too."""
    title, (_, sentence) = script["title"], banner(script["logline"]) or ("", "")
    pitch = " ".join(str((facts.get("story") or {}).get("title") or "").split())
    name = first_name(sentence, facts) if sentence else ""
    plain = {word for word in _words_only(f"{sentence} {pitch}").split() if len(word) > 3 or word.isdigit()}
    found = [f"title has {len(title)} letters; at most {TITLE}"] if len(title) > TITLE else []
    if title.isupper():
        found.append("title must not be in capitals")
    if plain and not (name and _words_only(name) in _words_only(title)) and len(plain & set(_words_only(title).split())) < 2:
        found.append("title must say what happened, with the real name of the company, the product or the thing" + (f', such as "{pitch}"' if pitch and len(pitch) <= TITLE else ""))
    return found


def problems(script: dict, facts: dict, language: str) -> list[str]:
    found = [f"segment {i} hook must be in sentence case, not capitals" for i, segment in enumerate(script["segments"], 1)
             if segment["hook"].isupper() and " " in segment["hook"].strip()]
    everything = [_words_only(text) for text in _strings(script)]   # the names and directions too
    found += _banner_problems(script["logline"], facts) + _opening_problems(script, facts)
    if str(facts.get("fetched") or CLEAR) >= CLEAR:
        found += _title_problems(script, facts)
    return found + [f"BORROWED: {phrase!r} belongs to another show; write something of Norbert's own"
                    for phrase in BORROWED if any(_words_only(phrase) in text for text in everything)]


def describe(card: dict, language: str) -> str:
    """The card in words, for the script book."""
    said = {"title": lambda: card["subtitle"], "stat": lambda: f"{card['big']}, {card['label']}", "list": lambda: "; ".join(card["items"]),
            "versus": lambda: " / ".join(f"{card[side]['name']}: {card[side]['value']}" for side in ("left", "right"))}[card["type"]]()
    return f"{card['title']}. {said}" + (f" [{card['button']}]" if card.get("button") else "")
