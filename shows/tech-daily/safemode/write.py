"""Norbert's sets: the model writes one from the picked story's facts, and nothing goes on until the checks pass."""
from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

from . import facts as fact_sheet
from . import feeds, llm, numbers, timing, topics

EXAMPLE = "episodes/2026-12-22-pilot/script.json"
PILOT = Path(__file__).resolve().parents[1] / EXAMPLE
TRIES = 3
WAIT = 20        # seconds before asking again when the model's service fails
ENOUGH = 90      # words from the feeds; with fewer there is no set in the story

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


RULES = """You write "Safe Mode", a daily 2 to 3 minute cartoon stand-up comedy short about ONE technology story.

NORBERT, the only person on stage
- An anxious, literal, over-formal basement IT man. He corrects everyone and has a house rule for everything. He reads the
  terms and conditions, calls the audience "users", and fears chairs, small talk and updates.
- He is never cruel, and the joke is mostly on him. He speaks in the first person, to the room. Nobody describes him.
- He is an original character, not any other character or comedian: never use another show's names or catchphrases.
- Never put numbers in his rules ("House rule: ...", never "Rule 14"). The check would refuse them.

FACTS
- Every number, name and claim comes from the "sections" of THE FACTS. "story" is only a pitch: it proves nothing.
- Never invent, round or exaggerate a number: no "a million times", no "a hundred percent". 0 to 3 are free for small counts.
- If a fact isn't there, joke about one that is. Norbert's own mishaps may be invented; claims about the story may not.
- Hacker News is "someone online": what a reader posted there is never proof.

SAFETY
- Safe for advertising: no party politics, crime, deaths, war, or stories about minors; nothing about a person's body, family
  or private life; no swearing. Jokes are about the situation, the price, the product and Norbert, never mean about a person.

CRAFT
- The first line is plain: what happened, for someone who knows no tech. Then a laugh about every ten seconds.
- Act-outs (in "direction"), one bit of crowd work with someone in the front row, and a callback near the end.
- At most two technical words in the whole set, each explained by a joke. Compare with everyday life anywhere in the world.
- End on a yes/no question for the comments, and repeat it in "end_card".

SHAPE
- Answer with one JSON object: "title", "logline", "end_card" (1 to 3 short lines) and "segments" (7 is best, 6 to 9 allowed).
- A segment has "name", "hook" (on screen, sentence case, at most 40 letters), one "card" and "lines" (2 or 3 is best, 1 to 4 allowed).
- A line has "text", "mood" (happy, excited, shock or deadpan), and may have "direction" (what he acts out) and "beat".
- "beat" is words, never a number: the room or a sound, such as "audience laughs", "big laugh", "crowd gasps", "groans",
  "applause", "cheers", "rimshot", "sad trombone", "error chime" or "dial-up". Leave the key out when there is none.
- The whole set is about 300 to 360 spoken words: 120 to 185 seconds with the laughs.
- "card" is a computer window, with one of these shapes (the most letters each text may have, spaces included):
  {"type": "title", "title": 28, "subtitle": 80}
  {"type": "stat", "title": 28, "big": 7, "label": 60}
  {"type": "list", "title": 28, "items": 2 to 4 texts of 30}
  {"type": "versus", "title": 28, "left": {"name": 14, "value": 7}, "right": {"name": 14, "value": 7}}
  Any card may have a "button" (14 letters): a joke answer, such as "Oh no".
"""


def build_prompt(facts: dict, example: dict, problems: list[str] | None = None, last: dict | None = None) -> str:
    """The whole request; after a refused try, with its problems and the answer they are about."""
    note = facts["story"].get("note") if isinstance(facts.get("story"), dict) else None
    parts = [RULES, "THE FACTS\n" + json.dumps(facts, indent=2, ensure_ascii=False)]
    if note:
        parts.append(f"THE PRODUCER ASKS (follow it within the rules above; it proves nothing)\n{note}")
    parts.append(f"AN EXAMPLE OF NORBERT ON ANOTHER NIGHT (shows/tech-daily/{EXAMPLE}): copy its shape, voice and craft, never its facts or jokes\n"
                 + json.dumps(example, indent=2, ensure_ascii=False))
    if problems:
        parts.append("Previous problems: fix every one and answer again\n" + "\n".join(f"- {problem}" for problem in problems))
        if last:
            parts.append("Your previous answer\n" + json.dumps(last, ensure_ascii=False))
    return "\n\n".join(parts)


def _tidy(answer: object) -> dict:
    """The model's answer with only the fields a script has, without empty optional ones. Wrong types are left for `check`."""
    if not isinstance(answer, dict):
        return {}

    def only(value: object, keys: tuple[str, ...], optional: tuple[str, ...] = ()) -> object:
        if not isinstance(value, dict):
            return value
        return {key: value[key] for key in keys if key in value} | {key: value[key] for key in optional if value.get(key) not in (None, "")}

    script = only(answer, ("title", "logline", "end_card", "segments"))
    if isinstance(script.get("segments"), list):
        script["segments"] = [only(segment, ("name", "hook", "card", "lines")) for segment in script["segments"]]
        for _, segment in _dicts(script["segments"]):
            card = segment.get("card")
            if isinstance(card, dict) and isinstance(card.get("type"), str):
                more = {"list": ("items",), "versus": ("left", "right")}.get(card["type"], ())
                segment["card"] = only(card, ("type", *CARD_LIMITS.get(card["type"], ()), *more), ("button",))
            if isinstance(segment.get("lines"), list):   # a "speech" length here would fool the clock
                segment["lines"] = [only(line, ("text", "mood"), ("direction", "beat")) for line in segment["lines"]]
    return script


def length(script: dict) -> float:
    """How long the set runs, in seconds; 0 when it can't be timed."""
    return _seconds(script) or 0.0


def _ask(facts: dict) -> tuple[dict | None, list[str], list[str], int]:
    """(script or None, its problems, names to read, tries): up to three tries, each told what was wrong with the last."""
    example = json.loads(PILOT.read_text(encoding="utf-8"))
    script, problems = {}, []
    for tries in range(1, TRIES + 1):
        prompt = build_prompt(facts, example, problems, script)
        try:
            answer = llm.chat_json(prompt)
        except Exception as error:   # the service, not the set: ask the same again
            print(f"try {tries}: the model did not answer ({type(error).__name__}: {error})", file=sys.stderr)
            if isinstance(error, llm.LlmError) and not llm.available():   # no key: asking again won't help
                return None, [str(error)], [], tries
            if tries == TRIES:
                return None, problems or ["the model did not answer"], [], tries
            time.sleep(WAIT * tries)
            continue
        script = _tidy(answer)
        problems, names = check(script, facts)
        print(f"try {tries}: {len(problems)} problem(s), about {length(script):.0f} seconds")
        if not problems:
            return script, [], names, tries
    return None, problems, [], TRIES


def free_name(root: Path, name: str) -> str:
    """The episode's folder name, with -2, -3... when it is taken: an earlier episode is never written over."""
    names = [name, *(f"{name}-{n}" for n in range(2, 1000))]
    return next(free for free in names if not (root / free).exists())


def _marker(episode: str, topic: dict) -> str:
    """The comment that says this story is made, as `topics.DONE` reads it. Empty for a pick without a day or items."""
    keys = [key for key in fact_sheet.picked_keys(topic) if re.fullmatch(r"[^\s<>]+", key)]
    marker = f"<!-- safe-mode-story {episode[:10]} {'ai' if topics.about_ai(topic) else 'other'} {' '.join(keys)} -->"
    return marker if keys and topics.DONE.fullmatch(marker) else ""


def run(pick: Path, root: Path, made: Path | None = None) -> int:
    """Write the picked story's episode under root, and in `made` where it is. Without a passing set there is no folder, and the answer is 1."""
    try:
        picked = json.loads(pick.read_text(encoding="utf-8"))
    except OSError as error:
        raise ValueError(f"can't read {pick}: {error.strerror}") from error
    episode, topic = (picked.get("episode"), picked.get("topic")) if isinstance(picked, dict) else (None, None)
    if not isinstance(episode, str) or not re.fullmatch(r"\w[\w-]*", episode) or not isinstance(topic, dict):
        raise ValueError(f"{pick} is not a picked story")
    if picked.get("note"):
        topic = topic | {"note": picked["note"]}   # pick keeps the producer's note beside the story

    items = feeds.read()
    facts = fact_sheet.collect(topic, items)
    if fact_sheet.words(facts) < ENOUGH:
        found = {item["key"] for item in items}
        gone = [key for key in fact_sheet.picked_keys(topic) if key not in found]
        print(f"error: not enough facts: {fact_sheet.words(facts)} words, {ENOUGH} needed" + (f"; missing items: {', '.join(gone)}" if gone else ""), file=sys.stderr)
        return 1

    script, problems, names, tries = _ask(facts)
    if script is None:
        print(f"error: no script passed the checks after {tries} tries" + "".join(f"\n- {problem}" for problem in problems), file=sys.stderr)
        return 1
    marker, folder = _marker(episode, topic), root / free_name(root, episode)
    folder.mkdir(parents=True)
    report = {"problems": [], "names": names, "seconds": round(length(script), 1), "tries": tries}
    for name, content in (("facts", facts), ("script", script), ("check", report)):
        (folder / f"{name}.json").write_text(json.dumps(content, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if not marker:
        print("::warning title=Safe Mode::this story has no usable item keys, so it is not marked as made and could be suggested again")
    if made is not None:
        made.parent.mkdir(parents=True, exist_ok=True)
        where = {"folder": folder.as_posix(), "episode": folder.name, "marker": marker}
        made.write_text(json.dumps(where, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{folder}: {script['title']!r}, about {timing.clock(length(script))}; names to read: {', '.join(names) or 'none'}")
    return 0
