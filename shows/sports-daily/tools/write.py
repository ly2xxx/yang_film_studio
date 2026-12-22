"""Write a Bounce Back stand-up set (script.json) from an episode's facts.json with Ollama, and check it.

    python write.py write <episode-folder> [--topic topic.json]   # asks Ollama, checks, writes script.json
    python write.py check <episode-folder>                        # checks a script.json written by hand

The checks are code, not the model: the shape the animation and the book need, a running time of
about two to three minutes, and every number in the set (digits or words, cards included) found in
facts.json. A failed check goes back to the model with the problems listed, up to three tries.
Capitalised words that are not in the facts (possible names) are listed for a person to read.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import book  # noqa: E402
import llm  # noqa: E402

HERE = Path(__file__).resolve().parent
EXAMPLE = HERE.parent / "episodes" / "2026-12-22-man-united" / "script.json"
MOODS = ("happy", "excited", "shock", "deadpan")
CARDS = ("title", "score", "stat", "list")
SECONDS = (120.0, 185.0)   # the set's estimated length (speech and laughs), before the walk-on and end card
TRIES = 3

UNITS = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen "
                                    "fourteen fifteen sixteen seventeen eighteen nineteen".split())}
TENS = {w: 10 * i for i, w in enumerate("_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()) if w != "_"}
ORDINALS = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6, "seventh": 7, "eighth": 8, "ninth": 9,
            "tenth": 10, "eleventh": 11, "twelfth": 12, "thirteenth": 13, "twentieth": 20, "thirtieth": 30}
FREE = {0, 1, 2, 3}   # small counts ("one story", "two mince pies") are allowed without a source
COMMON = set("""I I'm I've I'd I'll OK Max Bounce Back Sunday Monday Tuesday Wednesday Thursday Friday Saturday January February
March April May June July August September October November December Christmas Eve Day New Year Santa Mr Mrs Ms
Yes No Hey Oh Well So And But Now Then Look Listen Folks Ladies Gentlemen Thank You Sir God Okay Wow Seriously
Right Nobody Somebody Everybody""".split())


CN_DIGITS = {"零": 0, "〇": 0, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}
CN_UNITS = {"十": 10, "百": 100, "千": 1000}


def chinese_number(run: str) -> int:
    """十三 is 13, 三十四 is 34, 二十 is 20, 一九三六 (a year read digit by digit) is 1936."""
    if not any(ch in CN_UNITS for ch in run):
        return int("".join(str(CN_DIGITS[ch]) for ch in run))
    total, digit = 0, None
    for ch in run:
        if ch in CN_UNITS:
            total += (1 if digit is None else digit) * CN_UNITS[ch]
            digit = None
        else:
            digit = CN_DIGITS[ch]
    return total + (digit or 0)


def numbers(text: str) -> set[int]:
    """Every number written in digits, English words ("nineteen thirty-six" is 1936) or Chinese numerals."""
    out = {int(m.replace(",", "")) for m in re.findall(r"\d[\d,]*", text)}
    out |= {chinese_number(run) for run in re.findall(r"[零〇一二两三四五六七八九十百千]+", text)}
    value = None
    for word in re.findall(r"[a-z]+", text.lower().replace("-", " ")):
        v = UNITS.get(word, TENS.get(word))
        if word in ORDINALS:
            v = ORDINALS[word]
        if v is None:
            if word == "hundred" and value:
                value *= 100
                continue
            if word == "thousand" and value:
                value *= 1000
                continue
            if value is not None:
                out.add(value)
            value = None
            continue
        if value is None:
            value = v
        elif value >= 20 and value % 10 == 0 and v < 10:
            value += v
        elif 10 <= value < 100 and v >= 10:   # a year said in two halves
            value = value * 100 + v
        else:
            out.add(value)
            value = v
    if value is not None:
        out.add(value)
    return out


def script_text(script: dict) -> list[tuple[str, str]]:
    """(where, text) for everything the audience hears or sees."""
    out = [("title", script.get("title", ""))] + [("end card", x) for x in script.get("end_card", [])]
    for i, seg in enumerate(script.get("segments", []), 1):
        g = seg.get("graphic", {})
        out.append((f"segment {i} hook", seg.get("hook", "")))
        out.append((f"segment {i} card", book.describe(g) if g.get("type") in CARDS else json.dumps(g)))
        for j, line in enumerate(seg.get("lines", []), 1):
            out.append((f"segment {i} line {j}", line.get("text", "")))
    return out


def estimate(script: dict) -> float:
    return sum(book.line_seconds(line) for seg in script.get("segments", []) for line in seg.get("lines", []))


def check(script: dict, facts: dict) -> tuple[list[str], list[str]]:
    """(problems the model must fix, words a person should look at)."""
    problems: list[str] = []
    segments = script.get("segments")
    if not isinstance(segments, list) or not 5 <= len(segments) <= 10:
        problems.append("segments must be a list of 6 to 9 segments")
        segments = segments if isinstance(segments, list) else []
    if not script.get("title"):
        problems.append("title is missing")
    end = script.get("end_card")
    if not isinstance(end, list) or not 1 <= len(end) <= 3 or not all(isinstance(x, str) and x for x in end):
        problems.append("end_card must be a list of 1 to 3 short lines")
    for i, seg in enumerate(segments, 1):
        where = f"segment {i}"
        if not isinstance(seg, dict):
            problems.append(f"{where} is not an object")
            continue
        if not seg.get("name") or not seg.get("hook"):
            problems.append(f"{where} needs a name and a hook")
        elif len(seg["hook"]) + len(book.CJK.findall(seg["hook"])) > 34:   # a Chinese character is as wide as two letters
            problems.append(f"{where} hook is too long: at most 34 letters or 17 Chinese characters")
        g = seg.get("graphic") or {}
        kind = g.get("type")
        need = {"title": ("title",), "score": ("away", "home"), "stat": ("big", "label"), "list": ("title", "items")}.get(kind)
        if need is None:
            problems.append(f"{where} graphic type must be one of {', '.join(CARDS)}")
        elif any(not g.get(k) for k in need):
            problems.append(f"{where} {kind} card needs {', '.join(need)}")
        elif kind == "score" and not all(isinstance(g[s], dict) and "name" in g[s] and "score" in g[s] for s in ("away", "home")):
            problems.append(f"{where} score card: away and home need name and score")
        elif kind == "list" and (not isinstance(g["items"], list) or len(g["items"]) > 5):
            problems.append(f"{where} list card: items must be a list of at most 5")
        elif kind == "stat" and len(str(g["big"])) > 8:
            problems.append(f"{where} stat card: big must be at most 8 characters")
        lines = seg.get("lines")
        if not isinstance(lines, list) or not 1 <= len(lines) <= 4:
            problems.append(f"{where} needs 1 to 4 lines")
            continue
        for j, line in enumerate(lines, 1):
            if not isinstance(line, dict) or not str(line.get("text", "")).strip():
                problems.append(f"{where} line {j} has no text")
            elif line.get("mood") not in MOODS:
                problems.append(f"{where} line {j} mood must be one of {', '.join(MOODS)}")
    if problems:
        return problems, []
    seconds = estimate(script)
    if not SECONDS[0] <= seconds <= SECONDS[1]:
        problems.append(f"the set runs about {seconds:.0f} seconds; it must run {SECONDS[0]:.0f} to {SECONDS[1]:.0f} "
                        f"(about 330 to 420 spoken words with the laughs)")
    source = json.dumps(facts, ensure_ascii=False)
    known = numbers(source)
    for where, text in script_text(script):
        extra = sorted(n for n in numbers(text) - known if n not in FREE)
        if extra:
            problems.append(f"{where}: {', '.join(map(str, extra))} not in the facts ({text[:90]!r})")
    lower = source.lower()
    names = set()
    for _, text in script_text(script):
        text = re.sub(r"(^|[.!?…:;]\s+|[\"'‘“(]\s*)[A-Z][\w'’]*", r"\1", text)   # the word that opens a sentence or a quote
        for word in re.findall(r"\b[A-Z][a-zA-Z'’]+", text):   # (Chinese has no capitals: its names are read by a person)
            base = word.rstrip("'’s") if word.endswith(("'s", "’s")) else word
            if base not in COMMON and base.lower() not in lower and not base.isupper():
                names.add(base)
    return problems, sorted(names)


PROMPT = """You write "Bounce Back", a daily 2-3 minute cartoon stand-up comedy short about ONE sports story.
The comic is Max, an original character: an armchair fan who has never finished a jog, warm, quick,
a little self-deprecating. He is not any real comedian; never copy a real comic's catchphrases or bits.

THE STORY
{story}

THE FACTS (the only source of truth)
{facts}

RULES
- Every number, name, date, score, quote and claim comes from THE FACTS. Never invent or round a
  number, never add a player, a record or a history the facts do not state. If a fact is not there,
  joke about something that is. Numbers may be digits or words, but they must match the facts.
- Jokes target the situation, the numbers, the fans' pain and Max himself; never mean about a
  player's body, family, private life, race, religion or nationality; nothing about injuries, deaths
  or crimes as punchlines; no swearing. Family friendly, but with bite.
- Stand-up craft: the first line states the hook. A laugh about every ten seconds. Use act-outs
  (a "direction" telling Max what to mime), one bit of crowd work (talking to someone in the front
  row), the rule of three, a deadpan tag after a big laugh, and a callback in the closer.
- Shape: {segments} segments, 2 or 3 lines each, about 330 to 420 spoken words in all (2-3 minutes).
  Segment 1 sets up the story; the last segment is the closer, ending on a yes/no question for the
  comments (repeat it in end_card).
- Each segment has a hook: an on-screen line, CAPITALS, at most 34 characters, with the shocking fact.
- Each segment has one card ("graphic"), one of:
  {{"type": "title", "title": "...", "subtitle": "..."}}
  {{"type": "score", "away": {{"name": "...", "score": 2}}, "home": {{"name": "...", "score": 3}}, "note": "..."}}
  {{"type": "stat", "big": "20th", "label": "..."}}   (big: at most 8 characters)
  {{"type": "list", "title": "...", "items": ["...", "..."]}}   (at most 5 items)
- Each line: "text" (what Max says), "mood" (one of happy, excited, shock, deadpan), optional
  "direction" (an act-out) and optional "beat" (the audience: "audience laughs", "big laugh",
  "groans", "applause", "cheers", or a sound: "rimshot", "sad trombone", "air horn").
- "games": the ids of the games a segment talks about, from the facts' games ({games}), else [].
{note}
Answer with JSON only, in exactly this shape (this example is another episode: copy its shape and
its craft, never its facts or jokes):
{example}
"""


def facts_text(facts: dict) -> str:
    parts = []
    for g in facts.get("games", []):
        parts.append(f"GAME {g['id']} ({g.get('league', '')}, {g.get('date', '')}): {g['away']['name']} {g['away']['score']}, "
                     f"{g['home']['name']} {g['home']['score']} ({g.get('status', '')})")
    for s in facts.get("sections", []):
        parts.append(s["title"].upper() + "\n" + "\n".join(f"- {line}" for line in s["lines"]))
    return "\n\n".join(parts)


def prompt(facts: dict, topic: dict) -> str:
    story = facts.get("story") or {}
    story = {**story, **{k: topic[k] for k in ("title", "why", "angle", "hook", "joke") if topic.get(k)}}
    note = topic.get("note") or story.get("note")
    example = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    return PROMPT.format(
        story="\n".join(f"{k}: {v}" for k, v in story.items() if k != "note") or "(see the facts)",
        facts=facts_text(facts), segments="7 to 9",
        games=", ".join(g["id"] for g in facts.get("games", [])) or "none",
        note=f"- The producer asks: {note}\n" if note else "",
        example=json.dumps({k: example[k] for k in ("title", "logline", "end_card", "segments")}, ensure_ascii=False, indent=1))


def finish(script: dict, facts: dict, folder: Path) -> dict:
    """Add the show's fixed fields and keep only known game ids."""
    ids = {g["id"] for g in facts.get("games", [])}
    for seg in script["segments"]:
        seg["games"] = [str(x) for x in seg.get("games", []) if str(x) in ids]
        for line in seg["lines"]:
            if line.get("beat") in ("", None):
                line.pop("beat", None)
            if line.get("direction") in ("", None):
                line.pop("direction", None)
    names = [f"{g['away']['name']} {g['away']['score']}, {g['home']['name']} {g['home']['score']}" for g in facts.get("games", [])]
    return {"show": "Bounce Back", "host": "Max", "style": "stand-up", "episode": folder.name,
            "title": script["title"], "logline": script.get("logline", ""),
            "facts_note": "Facts: ESPN" + (f" ({'; '.join(names)})" if names else "") + "; see the fact sheet.",
            "end_card": script["end_card"], "segments": script["segments"]}


def write(folder: Path, topic: dict) -> int:
    facts = json.loads((folder / "facts.json").read_text(encoding="utf-8"))
    ask = prompt(facts, topic)
    problems: list[str] = []
    for attempt in range(1, TRIES + 1):
        text = ask if not problems else ask + "\n\nYOUR LAST ANSWER HAD THESE PROBLEMS; fix every one and answer again:\n" + \
            "\n".join(f"- {p}" for p in problems) + "\n\nYOUR LAST ANSWER:\n" + json.dumps(script, ensure_ascii=False)
        script = llm.chat_json(text)
        problems, names = check(script, facts)
        print(f"try {attempt}: {len(problems)} problem(s)" + (f", about {estimate(script):.0f}s" if not problems else ""))
        for p in problems:
            print(f"  - {p}")
        if not problems:
            final = finish(script, facts, folder)
            (folder / "script.json").write_text(json.dumps(final, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            (folder / "check.json").write_text(json.dumps({"tries": attempt, "seconds": round(estimate(final)), "names_to_read": names},
                                                          indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            print(f"script.json: {final['title']!r}, {len(final['segments'])} segments; names to read: {', '.join(names) or 'none'}")
            return 0
    (folder / "check.json").write_text(json.dumps({"tries": TRIES, "problems": problems}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"[ERR] no script passed the checks after {TRIES} tries", file=sys.stderr)
    return 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=("write", "check"))
    parser.add_argument("episode", help="episode folder with facts.json")
    parser.add_argument("--topic", help="the picked story (topics.py pick), for its angle and the producer's note")
    args = parser.parse_args(argv)
    folder = Path(args.episode)
    if args.command == "write":
        topic = json.loads(Path(args.topic).read_text(encoding="utf-8")) if args.topic else {}
        return write(folder, topic)
    facts = json.loads((folder / "facts.json").read_text(encoding="utf-8"))
    script = json.loads((folder / "script.json").read_text(encoding="utf-8"))
    problems, names = check(script, facts)
    for p in problems:
        print(f"- {p}")
    print(f"{len(problems)} problem(s); about {estimate(script):.0f}s; names to read: {', '.join(names) or 'none'}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
